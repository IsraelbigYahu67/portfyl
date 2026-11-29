import { dayNumber, readDepositRows, xirr, xirrFromDeposits } from "./xirr";

describe("dayNumber", () => {
  it("reads real calendar dates and rejects everything else", () => {
    expect(dayNumber("1990-01-01")).toBe(7305);
    expect(dayNumber("1989-12-31")).toBeNull();
    expect(dayNumber("2024-03-01") - dayNumber("2024-02-28")).toBe(2);
    expect(dayNumber("2024-02-29")).not.toBeNull();
    for (const bad of ["2023-02-29", "2024-13-01", "2024-00-10", "2024-1-5", "", null, undefined, "2024-01-01T00:00", "1800-01-01", "2200-01-01"]) {
      expect(dayNumber(bad)).toBeNull();
    }
  });
});

describe("xirr", () => {
  it("matches the spreadsheet documentation example (37.34 %)", () => {
    const result = xirr([
      { date: "2008-01-01", amount: -10000 },
      { date: "2008-03-01", amount: 2750 },
      { date: "2008-10-30", amount: 4250 },
      { date: "2009-02-15", amount: 3250 },
      { date: "2009-04-01", amount: 2750 },
    ]);
    expect(result.ok).toBe(true);
    expect(result.rate).toBeCloseTo(0.373362535, 6);
  });

  it("is exactly 10 % for money that grows 10 % in 365 days", () => {
    const result = xirr([{ date: "2021-01-01", amount: -1000 }, { date: "2022-01-01", amount: 1100 }]);
    expect(result.ok).toBe(true);
    expect(result.rate).toBeCloseTo(0.1, 10);
    expect(result.ratePct).toBeCloseTo(10, 8);
    expect(result.spanDays).toBe(365);
    expect(result.shortPeriod).toBe(false);
  });

  it("is a zero rate when you get back exactly what you put in", () => {
    const result = xirr([{ date: "2021-01-01", amount: -1000 }, { date: "2023-06-01", amount: 1000 }]);
    expect(result.ok).toBe(true);
    expect(result.rate).toBeCloseTo(0, 10);
  });

  it("gives a negative rate for a loss", () => {
    const result = xirr([{ date: "2021-01-01", amount: -1000 }, { date: "2022-01-01", amount: 900 }]);
    expect(result.rate).toBeCloseTo(-0.1, 10);
  });

  it("does not depend on the order of the rows", () => {
    const flows = [
      { date: "2022-01-01", amount: -500 },
      { date: "2023-01-01", amount: -500 },
      { date: "2024-01-01", amount: 1200 },
    ];
    expect(xirr([...flows].reverse()).rate).toBeCloseTo(xirr(flows).rate, 12);
  });

  it("marks a period shorter than a year as a short period", () => {
    const result = xirr([{ date: "2024-01-01", amount: -1000 }, { date: "2024-04-01", amount: 1010 }]);
    expect(result.ok).toBe(true);
    expect(result.shortPeriod).toBe(true);
    expect(result.rate).toBeGreaterThan(0.04);
  });

  it("is an error, never a number, when the flows never change sign", () => {
    expect(xirr([{ date: "2021-01-01", amount: -1000 }, { date: "2022-01-01", amount: -50 }])).toEqual({ ok: false, error: "no_sign_change" });
    expect(xirr([{ date: "2021-01-01", amount: 1000 }, { date: "2022-01-01", amount: 50 }])).toEqual({ ok: false, error: "no_sign_change" });
    expect(xirr([{ date: "2021-01-01", amount: 0 }, { date: "2022-01-01", amount: 0 }])).toEqual({ ok: false, error: "no_sign_change" });
  });

  it("is an error when everything happens on one day", () => {
    expect(xirr([{ date: "2021-01-01", amount: -1000 }, { date: "2021-01-01", amount: 1100 }])).toEqual({ ok: false, error: "no_time_span" });
  });

  it("is an error for too few, unreadable or non-finite rows", () => {
    expect(xirr([])).toEqual({ ok: false, error: "too_few" });
    expect(xirr([{ date: "2021-01-01", amount: -1000 }])).toEqual({ ok: false, error: "too_few" });
    expect(xirr(null)).toEqual({ ok: false, error: "too_few" });
    expect(xirr([{ date: "2021-02-30", amount: -1000 }, { date: "2022-01-01", amount: 1100 }])).toEqual({ ok: false, error: "invalid_date" });
    expect(xirr([{ date: "2021-01-01", amount: NaN }, { date: "2022-01-01", amount: 1100 }])).toEqual({ ok: false, error: "invalid_amount" });
    expect(xirr([{ date: "2021-01-01", amount: "-1000" }, { date: "2022-01-01", amount: 1100 }])).toEqual({ ok: false, error: "invalid_amount" });
  });
});

describe("readDepositRows", () => {
  it("skips empty rows, reads numbers with a comma and reports bad rows by position", () => {
    const { deposits, invalidRows } = readDepositRows([
      { date: "2022-01-17", amount: "100 000" },
      { date: "", amount: "" },
      { date: "2022-05-01", amount: "" },
      { date: "2022-13-01", amount: "10" },
      { date: "2022-06-01", amount: "1 500,5" },
      { date: "2022-07-01", amount: "0" },
      { date: "", amount: "abc" },
    ]);
    expect(deposits).toEqual([{ date: "2022-01-17", amount: 100000 }, { date: "2022-06-01", amount: 1500.5 }]);
    expect(invalidRows).toEqual([3, 4, 6, 7]);
  });
});

describe("xirrFromDeposits", () => {
  const deposits = [{ date: "2021-01-01", amount: 1000 }];

  it("counts deposits as money out and the account value as money in", () => {
    const result = xirrFromDeposits({ deposits, endDate: "2022-01-01", endValue: 1100 });
    expect(result.ok).toBe(true);
    expect(result.ratePct).toBeCloseTo(10, 8);
    expect(result).toMatchObject({ totalIn: 1000, totalOut: 0, profit: 100 });
  });

  it("treats a negative deposit as a withdrawal and includes it in the profit", () => {
    const result = xirrFromDeposits({
      deposits: [{ date: "2021-01-01", amount: 1000 }, { date: "2021-07-01", amount: -200 }],
      endDate: "2022-01-01",
      endValue: 1000,
    });
    expect(result.ok).toBe(true);
    expect(result).toMatchObject({ totalIn: 1000, totalOut: 200, profit: 200 });
    expect(result.rate).toBeGreaterThan(0);
  });

  it("is an error when there is no deposit, no value or the value is before a deposit", () => {
    expect(xirrFromDeposits({ deposits: [], endDate: "2022-01-01", endValue: 1100 })).toEqual({ ok: false, error: "no_deposits" });
    expect(xirrFromDeposits({ deposits, endDate: "2022-01-01", endValue: 0 })).toEqual({ ok: false, error: "end_value" });
    expect(xirrFromDeposits({ deposits, endDate: "2022-01-01", endValue: NaN })).toEqual({ ok: false, error: "end_value" });
    expect(xirrFromDeposits({ deposits, endDate: "2022-01-01", endValue: -5 })).toEqual({ ok: false, error: "end_value" });
    expect(xirrFromDeposits({ deposits, endDate: "2020-12-31", endValue: 1100 })).toEqual({ ok: false, error: "end_before_deposit" });
    expect(xirrFromDeposits({ deposits, endDate: "", endValue: 1100 })).toEqual({ ok: false, error: "invalid_date" });
  });

  it("is an error, never a number, when every row is a withdrawal (no sign change)", () => {
    const result = xirrFromDeposits({ deposits: [{ date: "2021-01-01", amount: -1000 }], endDate: "2022-01-01", endValue: 1100 });
    expect(result).toEqual({ ok: false, error: "no_sign_change" });
    expect(result).not.toHaveProperty("rate");
  });

  it("is an error when the deposit and the value are on the same day", () => {
    expect(xirrFromDeposits({ deposits, endDate: "2021-01-01", endValue: 1100 })).toEqual({ ok: false, error: "no_time_span" });
  });
});
