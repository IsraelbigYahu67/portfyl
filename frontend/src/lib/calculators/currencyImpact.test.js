import { currencyImpact, currencyScenarios, SCENARIO_RATE_CHANGES } from "./currencyImpact";

const base = { returnPct: 10, rateChangePct: -5, amount: 100000 };

describe("currencyImpact", () => {
  it("multiplies the two effects: 10 % and a 5 % fall of the currency give 4,5 %", () => {
    const result = currencyImpact(base);
    expect(result.ok).toBe(true);
    expect(result.totalReturnPct).toBeCloseTo(4.5, 10);
    expect(result.finalValue).toBeCloseTo(104500, 6);
    expect(result.gain).toBeCloseTo(4500, 6);
    expect(result.valueWithoutRateChange).toBeCloseTo(110000, 6);
  });

  it("splits the gain into a part from the investment and a part from the rate that add up exactly", () => {
    const result = currencyImpact(base);
    expect(result.investmentPart).toBeCloseTo(10000, 6);
    expect(result.rateEffect).toBeCloseTo(-5500, 6);
    expect(result.investmentPart + result.rateEffect).toBeCloseTo(result.gain, 8);
    for (const input of [{ returnPct: -20, rateChangePct: 15, amount: 5000 }, { returnPct: 33.3, rateChangePct: 7.7, amount: 12345.67 }]) {
      const other = currencyImpact(input);
      expect(other.investmentPart + other.rateEffect).toBeCloseTo(other.gain, 8);
    }
  });

  it("with no rate change the crown return equals the investment return, and the rate part is zero", () => {
    const result = currencyImpact({ ...base, rateChangePct: 0 });
    expect(result.totalReturnPct).toBeCloseTo(10, 10);
    expect(result.rateEffect).toBe(0);
  });

  it("with a zero investment return only the rate counts", () => {
    const result = currencyImpact({ ...base, returnPct: 0, rateChangePct: 8 });
    expect(result.totalReturnPct).toBeCloseTo(8, 10);
    expect(result.investmentPart).toBe(0);
    expect(result.rateEffect).toBeCloseTo(8000, 6);
  });

  it("handles a negative investment return and a rate that makes it worse or better", () => {
    const worse = currencyImpact({ returnPct: -20, rateChangePct: -10, amount: 1000 });
    expect(worse.totalReturnPct).toBeCloseTo(-28, 10);
    const better = currencyImpact({ returnPct: -20, rateChangePct: 10, amount: 1000 });
    expect(better.totalReturnPct).toBeCloseTo(-12, 10);
  });

  it("a total loss in the foreign currency stays a total loss in crowns", () => {
    const result = currencyImpact({ returnPct: -100, rateChangePct: 50, amount: 1000 });
    expect(result.ok).toBe(true);
    expect(result.finalValue).toBeCloseTo(0, 8);
    expect(result.totalReturnPct).toBeCloseTo(-100, 8);
  });

  it("returns an error code, never a number, for unusable input", () => {
    const cases = [
      [{ returnPct: -101 }, "return"],
      [{ returnPct: NaN }, "return"],
      [{ returnPct: 5000 }, "return"],
      [{ rateChangePct: -100 }, "rate"],
      [{ rateChangePct: NaN }, "rate"],
      [{ rateChangePct: Infinity }, "rate"],
      [{ amount: 0 }, "amount"],
      [{ amount: -1 }, "amount"],
      [{ amount: NaN }, "amount"],
      [{ amount: 2_000_000_000 }, "amount"],
    ];
    for (const [change, error] of cases) expect(currencyImpact({ ...base, ...change })).toEqual({ ok: false, error });
  });
});

describe("currencyScenarios", () => {
  it("lists one row per rate change, and the zero change matches the investment return", () => {
    const rows = currencyScenarios({ returnPct: 10, amount: 100000 });
    expect(rows.map((row) => row.rateChangePct)).toEqual([...SCENARIO_RATE_CHANGES]);
    expect(rows.find((row) => row.rateChangePct === 0).totalReturnPct).toBeCloseTo(10, 10);
    expect(rows.find((row) => row.rateChangePct === -10).finalValue).toBeCloseTo(99000, 6);
  });

  it("returns nothing for an unusable input", () => {
    expect(currencyScenarios({ returnPct: NaN, amount: 100000 })).toEqual([]);
    expect(currencyScenarios({ returnPct: 10, amount: 0 })).toEqual([]);
  });
});
