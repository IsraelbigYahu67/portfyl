import { dividendReinvestment } from "./dividendReinvestment";

const base = { initial: 100000, yieldPct: 3, dividendGrowthPct: 5, priceGrowthPct: 4, years: 20, reinvest: true };

describe("dividendReinvestment", () => {
  it("with flat prices and flat dividends, reinvesting compounds the yield and paying out adds it up", () => {
    const result = dividendReinvestment({ initial: 1000, yieldPct: 5, dividendGrowthPct: 0, priceGrowthPct: 0, years: 10, reinvest: true });
    expect(result.ok).toBe(true);
    expect(result.reinvested.value).toBeCloseTo(1000 * 1.05 ** 10, 6);
    expect(result.plain.value).toBeCloseTo(1000, 8);
    expect(result.plain.dividends).toBeCloseTo(500, 8);
    expect(result.plain.total).toBeCloseTo(1500, 8);
    expect(result.reinvested.dividends).toBeCloseTo(1000 * 1.05 ** 10 - 1000, 6);
  });

  it("in one year there is nothing to compound: both paths end on the same total", () => {
    const result = dividendReinvestment({ ...base, years: 1 });
    expect(result.rows).toHaveLength(1);
    expect(result.reinvested.value).toBeCloseTo(100000 * (1.04 + 0.03), 6);
    expect(result.extraFromReinvesting).toBeCloseTo(0, 6);
    expect(result.plain.dividends).toBeCloseTo(3000, 6);
  });

  it("with a zero dividend yield the two paths are the same and only the price grows", () => {
    const result = dividendReinvestment({ ...base, yieldPct: 0 });
    expect(result.reinvested.value).toBeCloseTo(100000 * 1.04 ** 20, 4);
    expect(result.plain.total).toBeCloseTo(result.reinvested.value, 4);
    expect(result.reinvested.dividends).toBe(0);
    expect(result.extraFromReinvesting).toBeCloseTo(0, 6);
  });

  it("with a falling price and falling dividends everything stays finite and reinvesting still adds shares", () => {
    const result = dividendReinvestment({ ...base, priceGrowthPct: -10, dividendGrowthPct: -5 });
    expect(result.ok).toBe(true);
    expect(Number.isFinite(result.reinvested.value)).toBe(true);
    expect(result.reinvested.value).toBeGreaterThan(result.plain.value);
    expect(result.plain.value).toBeLessThan(100000);
  });

  it("with a zero price growth and zero dividend growth the dividends of the plain path are yield * initial each year", () => {
    const result = dividendReinvestment({ initial: 2000, yieldPct: 4, dividendGrowthPct: 0, priceGrowthPct: 0, years: 5, reinvest: false });
    expect(result.rows.map((row) => Math.round(row.plainDividends))).toEqual([80, 160, 240, 320, 400]);
  });

  it("grows the dividend of year 2 by the dividend growth", () => {
    const result = dividendReinvestment({ initial: 1000, yieldPct: 4, dividendGrowthPct: 10, priceGrowthPct: 0, years: 2, reinvest: false });
    expect(result.plain.dividends).toBeCloseTo(40 + 44, 8);
  });

  it("reinvesting beats paying out when growth is positive over a longer time", () => {
    const result = dividendReinvestment(base);
    expect(result.reinvested.value).toBeGreaterThan(result.plain.total);
    expect(result.extraFromReinvesting).toBeCloseTo(result.reinvested.value - result.plain.total, 8);
  });

  it("picks the chosen path from the reinvest switch, and both paths are the same either way", () => {
    const yes = dividendReinvestment(base);
    const no = dividendReinvestment({ ...base, reinvest: false });
    expect(yes.chosen.total).toBeCloseTo(yes.reinvested.value, 8);
    expect(no.chosen.total).toBeCloseTo(no.plain.total, 8);
    expect(no.chosen.dividends).toBeCloseTo(no.plain.dividends, 8);
    expect(no.reinvested.value).toBeCloseTo(yes.reinvested.value, 8);
  });

  it("returns points from year 0 to the last year and rows from year 1", () => {
    const result = dividendReinvestment({ ...base, years: 5 });
    expect(result.points.map((point) => point.year)).toEqual([0, 1, 2, 3, 4, 5]);
    expect(result.points[0]).toEqual({ year: 0, reinvestedValue: 100000, plainTotal: 100000 });
    expect(result.rows.map((row) => row.year)).toEqual([1, 2, 3, 4, 5]);
    expect(result.points[5].reinvestedValue).toBe(result.reinvested.value);
  });

  it("returns an error code, never a number, for unusable input", () => {
    const cases = [
      [{ initial: 0 }, "initial"],
      [{ initial: -1 }, "initial"],
      [{ initial: NaN }, "initial"],
      [{ yieldPct: -1 }, "yield"],
      [{ yieldPct: 60 }, "yield"],
      [{ yieldPct: NaN }, "yield"],
      [{ dividendGrowthPct: 80 }, "dividend_growth"],
      [{ dividendGrowthPct: NaN }, "dividend_growth"],
      [{ priceGrowthPct: -90 }, "price_growth"],
      [{ priceGrowthPct: NaN }, "price_growth"],
      [{ years: 0 }, "years"],
      [{ years: 1.5 }, "years"],
      [{ years: 61 }, "years"],
      [{ reinvest: "yes" }, "reinvest"],
    ];
    for (const [change, error] of cases) expect(dividendReinvestment({ ...base, ...change })).toEqual({ ok: false, error });
  });
});
