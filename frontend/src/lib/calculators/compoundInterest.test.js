import { compoundInterest, LIMITS } from "./compoundInterest";

const base = { initial: 100000, deposit: 5000, frequency: "monthly", years: 20, annualReturnPct: 6 };

describe("compoundInterest", () => {
  it("grows a lump sum by exactly the yearly return after a year, whatever the deposit frequency", () => {
    for (const frequency of ["monthly", "quarterly", "yearly"]) {
      const result = compoundInterest({ initial: 1000, deposit: 0, frequency, years: 1, annualReturnPct: 5 });
      expect(result.ok).toBe(true);
      expect(result.finalValue).toBeCloseTo(1050, 8);
    }
  });

  it("with a zero return is the plain sum of the deposits", () => {
    const result = compoundInterest({ ...base, annualReturnPct: 0 });
    expect(result.finalValue).toBe(100000 + 5000 * 12 * 20);
    expect(result.totalInterest).toBe(0);
    expect(result.totalDeposited).toBe(result.finalValue);
  });

  it("with a negative return ends below what was deposited and reports a negative interest", () => {
    const result = compoundInterest({ ...base, annualReturnPct: -4 });
    expect(result.ok).toBe(true);
    expect(result.finalValue).toBeLessThan(result.totalDeposited);
    expect(result.totalInterest).toBeLessThan(0);
    expect(result.rows[0].interest).toBeLessThan(0);
  });

  it("handles one period: one yearly deposit for one year", () => {
    const result = compoundInterest({ initial: 0, deposit: 1000, frequency: "yearly", years: 1, annualReturnPct: 10 });
    expect(result.rows).toEqual([{ year: 1, deposited: 1000, interest: 0, balance: 1000 }]);
  });

  it("makes deposits at the end of each period", () => {
    // Two yearly deposits of 100 at 10 %: the first earns one year, the second none.
    const result = compoundInterest({ initial: 0, deposit: 100, frequency: "yearly", years: 2, annualReturnPct: 10 });
    expect(result.finalValue).toBeCloseTo(210, 8);
  });

  it("matches the closed-form annuity value for monthly deposits", () => {
    const monthly = 1.06 ** (1 / 12) - 1;
    const months = 240;
    const expected = 100000 * (1 + monthly) ** months + 5000 * (((1 + monthly) ** months - 1) / monthly);
    expect(compoundInterest(base).finalValue).toBeCloseTo(expected, 4);
  });

  it("returns one row per year with running totals", () => {
    const result = compoundInterest({ ...base, years: 3 });
    expect(result.rows.map((row) => row.year)).toEqual([1, 2, 3]);
    expect(result.rows[2].deposited).toBe(100000 + 5000 * 36);
    expect(result.rows[2].balance).toBe(result.finalValue);
    for (const row of result.rows) expect(row.interest).toBeCloseTo(row.balance - row.deposited, 6);
  });

  it("is an error state, never a number, for unusable input", () => {
    const cases = [
      [{ initial: NaN }, "initial"],
      [{ initial: -1 }, "initial"],
      [{ deposit: Infinity }, "deposit"],
      [{ deposit: -5 }, "deposit"],
      [{ years: 0 }, "years"],
      [{ years: 1.5 }, "years"],
      [{ years: LIMITS.maxYears + 1 }, "years"],
      [{ annualReturnPct: NaN }, "return"],
      [{ annualReturnPct: LIMITS.maxReturnPct + 1 }, "return"],
      [{ annualReturnPct: -100 }, "return"],
      [{ frequency: "daily" }, "frequency"],
      [{ initial: 0, deposit: 0 }, "nothing_invested"],
    ];
    for (const [override, error] of cases) {
      const result = compoundInterest({ ...base, ...override });
      expect(result).toEqual({ ok: false, error });
    }
  });
});
