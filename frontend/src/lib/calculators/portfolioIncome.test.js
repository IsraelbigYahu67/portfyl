import { portfolioIncome, requiredCapital, COMPARISON_RATES } from "./portfolioIncome";

const base = { monthlySpending: 40000, withdrawalRatePct: 4, inflationPct: 2.5, returnPct: 5, years: 30 };

describe("requiredCapital", () => {
  it("is the yearly spending divided by the withdrawal rate", () => {
    expect(requiredCapital(40000, 4)).toBeCloseTo(12_000_000, 6);
    expect(requiredCapital(10000, 5)).toBeCloseTo(2_400_000, 6);
  });
});

describe("portfolioIncome", () => {
  it("starts with the required capital and shows year 0 plus one point per year", () => {
    const result = portfolioIncome(base);
    expect(result.ok).toBe(true);
    expect(result.requiredCapital).toBeCloseTo(12_000_000, 6);
    expect(result.yearlySpending).toBe(480000);
    expect(result.points).toHaveLength(31);
    expect(result.points[0]).toEqual({ year: 0, balance: result.requiredCapital });
    expect(result.rows).toHaveLength(30);
    expect(result.rows[0].withdrawal).toBeCloseTo(480000, 6);
  });

  it("withdraws at the start of the year and grows the rest: one year by hand", () => {
    const result = portfolioIncome({ monthlySpending: 1000, withdrawalRatePct: 4, inflationPct: 2, returnPct: 5, years: 1 });
    expect(result.requiredCapital).toBeCloseTo(300000, 6);
    expect(result.rows).toHaveLength(1);
    expect(result.endBalance).toBeCloseTo((300000 - 12000) * 1.05, 6);
    expect(result.endBalanceToday).toBeCloseTo(((300000 - 12000) * 1.05) / 1.02, 6);
    expect(result.depletedInYear).toBeNull();
  });

  it("raises the withdrawal with inflation", () => {
    const result = portfolioIncome({ ...base, years: 3 });
    expect(result.rows[1].withdrawal).toBeCloseTo(480000 * 1.025, 6);
    expect(result.rows[2].withdrawal).toBeCloseTo(480000 * 1.025 ** 2, 6);
  });

  it("with a zero return and no inflation the capital lasts exactly capital / yearly spending years", () => {
    const flat = { monthlySpending: 1000, withdrawalRatePct: 10, inflationPct: 0, returnPct: 0 };
    const lasts = portfolioIncome({ ...flat, years: 10 });
    expect(lasts.depletedInYear).toBeNull();
    expect(lasts.endBalance).toBeCloseTo(0, 6);
    const runsOut = portfolioIncome({ ...flat, years: 15 });
    expect(runsOut.depletedInYear).toBe(11);
    expect(runsOut.rows).toHaveLength(11);
    expect(runsOut.rows[10]).toEqual({ year: 11, withdrawal: expect.closeTo(0, 6), balance: 0 });
    expect(runsOut.points).toHaveLength(16);
    expect(runsOut.points.slice(11).every((point) => point.balance === 0)).toBe(true);
    expect(runsOut.totalWithdrawn).toBeCloseTo(120000, 6);
  });

  it("a negative return runs out sooner than a zero return", () => {
    const flat = { ...base, inflationPct: 0, withdrawalRatePct: 6, years: 60 };
    const zero = portfolioIncome({ ...flat, returnPct: 0 });
    const negative = portfolioIncome({ ...flat, returnPct: -3 });
    expect(zero.depletedInYear).not.toBeNull();
    expect(negative.depletedInYear).toBeLessThan(zero.depletedInYear);
  });

  it("a return above inflation plus the withdrawal rate keeps growing the balance", () => {
    const result = portfolioIncome({ ...base, returnPct: 12, years: 10 });
    expect(result.depletedInYear).toBeNull();
    expect(result.endBalance).toBeGreaterThan(result.requiredCapital);
  });

  it("lists the capital for several withdrawal rates, the visitor's own one included, in order", () => {
    const standard = portfolioIncome(base);
    expect(standard.capitalByRate.map((entry) => entry.ratePct)).toEqual([...COMPARISON_RATES]);
    expect(standard.capitalByRate[2].capital).toBeCloseTo(12_000_000, 6);
    const custom = portfolioIncome({ ...base, withdrawalRatePct: 4.5 });
    expect(custom.capitalByRate.map((entry) => entry.ratePct)).toEqual([3, 3.5, 4, 4.5, 5, 6]);
  });

  it("returns an error code, never a number, for unusable input", () => {
    const cases = [
      [{ monthlySpending: 0 }, "spending"],
      [{ monthlySpending: -5 }, "spending"],
      [{ monthlySpending: NaN }, "spending"],
      [{ withdrawalRatePct: 0 }, "rate"],
      [{ withdrawalRatePct: 21 }, "rate"],
      [{ withdrawalRatePct: NaN }, "rate"],
      [{ inflationPct: 80 }, "inflation"],
      [{ inflationPct: Infinity }, "inflation"],
      [{ returnPct: -60 }, "return"],
      [{ returnPct: NaN }, "return"],
      [{ years: 0 }, "years"],
      [{ years: 2.5 }, "years"],
      [{ years: 61 }, "years"],
      [{ years: NaN }, "years"],
    ];
    for (const [change, error] of cases) {
      const result = portfolioIncome({ ...base, ...change });
      expect(result).toEqual({ ok: false, error });
    }
  });
});
