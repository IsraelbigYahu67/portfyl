import { feeImpact } from "./feeImpact";

const base = { initial: 100000, monthlyDeposit: 5000, years: 20, grossReturnPct: 6, terPct: 0.4, platformFeePct: 0.2, fxFeePct: 0.15 };

describe("feeImpact", () => {
  it("with no fees at all, both paths are the same and nothing is lost", () => {
    const result = feeImpact({ ...base, terPct: 0, platformFeePct: 0, fxFeePct: 0 });
    expect(result.ok).toBe(true);
    expect(result.lost).toBeCloseTo(0, 6);
    expect(result.lostPct).toBeCloseTo(0, 8);
    expect(result.finalWithFees).toBeCloseTo(result.finalWithoutFees, 6);
  });

  it("loses money with fees, and more with higher fees", () => {
    const small = feeImpact(base);
    const large = feeImpact({ ...base, terPct: 1.5 });
    expect(small.lost).toBeGreaterThan(0);
    expect(large.lost).toBeGreaterThan(small.lost);
    expect(small.netReturnPct).toBeCloseTo(5.4, 10);
  });

  it("a yearly cost of 1 % on a lump sum over one year costs 1 % of the grown value", () => {
    const result = feeImpact({ initial: 1000, monthlyDeposit: 0, years: 1, grossReturnPct: 10, terPct: 1, platformFeePct: 0, fxFeePct: 0 });
    expect(result.finalWithoutFees).toBeCloseTo(1100, 6);
    expect(result.finalWithFees).toBeCloseTo(1090, 6);
    expect(result.lost).toBeCloseTo(10, 6);
  });

  it("takes the conversion fee from the deposit before it is invested", () => {
    const result = feeImpact({ initial: 1000, monthlyDeposit: 0, years: 1, grossReturnPct: 0, terPct: 0, platformFeePct: 0, fxFeePct: 1 });
    expect(result.finalWithFees).toBeCloseTo(990, 8);
    expect(result.lost).toBeCloseTo(10, 8);
  });

  it("with a zero gross return the fees still cost money", () => {
    const result = feeImpact({ ...base, grossReturnPct: 0 });
    expect(result.finalWithoutFees).toBeCloseTo(100000 + 5000 * 240, 4);
    expect(result.lost).toBeGreaterThan(0);
  });

  it("with a negative gross return the fees make the loss larger", () => {
    const result = feeImpact({ ...base, grossReturnPct: -3 });
    expect(result.ok).toBe(true);
    expect(result.finalWithoutFees).toBeLessThan(result.invested);
    expect(result.finalWithFees).toBeLessThan(result.finalWithoutFees);
  });

  it("returns points from year 0 to the last year, ending at the totals", () => {
    const result = feeImpact({ ...base, years: 5 });
    expect(result.points.map((point) => point.year)).toEqual([0, 1, 2, 3, 4, 5]);
    expect(result.points[0]).toMatchObject({ invested: 100000, withoutFees: 100000 });
    expect(result.points[5].invested).toBe(100000 + 5000 * 60);
    expect(result.points[5].withFees).toBe(result.finalWithFees);
    expect(result.lostPct).toBeCloseTo((result.lost / result.finalWithoutFees) * 100, 10);
  });

  it("handles a single year and an account with only monthly deposits", () => {
    expect(feeImpact({ ...base, years: 1 }).ok).toBe(true);
    expect(feeImpact({ ...base, initial: 0 }).ok).toBe(true);
    expect(feeImpact({ ...base, monthlyDeposit: 0 }).ok).toBe(true);
  });

  it("is an error state, never a number, for unusable input", () => {
    const cases = [
      [{ initial: NaN }, "initial"],
      [{ monthlyDeposit: -1 }, "deposit"],
      [{ years: 0 }, "years"],
      [{ years: 2.5 }, "years"],
      [{ grossReturnPct: NaN }, "return"],
      [{ grossReturnPct: 80 }, "return"],
      [{ terPct: -0.1 }, "ter"],
      [{ platformFeePct: 11 }, "platform"],
      [{ fxFeePct: NaN }, "fx"],
      [{ initial: 0, monthlyDeposit: 0 }, "nothing_invested"],
    ];
    for (const [override, error] of cases) expect(feeImpact({ ...base, ...override })).toEqual({ ok: false, error });
  });
});
