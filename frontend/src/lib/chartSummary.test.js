import { describe, expect, it } from "vitest";
import { describeSeries, describeShares, summarizeSeries } from "./chartSummary";

const money = (n) => `$${n}`;
const t = (text, vars) => text.replace(/\{(\w+)\}/g, (match, key) => (key in (vars ?? {}) ? String(vars[key]) : match));

describe("summarizeSeries", () => {
  const points = [
    { date: "2025-01-01", value: 100 },
    { date: "2025-02-01", value: 140 },
    { date: "2025-03-01", value: 80 },
    { date: "2025-04-01", value: 120 },
  ];

  it("reports the ends, the lowest and the highest point", () => {
    expect(summarizeSeries(points, "value")).toEqual({
      firstDate: "2025-01-01", lastDate: "2025-04-01", start: 100, end: 120, min: 80, max: 140,
    });
  });

  it("skips points without a finite number, and uses the first and last real ones", () => {
    const gappy = [{ date: "a", value: null }, ...points, { date: "z", value: Number.NaN }, { date: "zz", value: "x" }];
    expect(summarizeSeries(gappy, "value")).toMatchObject({ firstDate: "2025-01-01", lastDate: "2025-04-01", start: 100, end: 120 });
  });

  it("gives null when there is nothing to describe", () => {
    expect(summarizeSeries([], "value")).toBeNull();
    expect(summarizeSeries(null, "value")).toBeNull();
    expect(summarizeSeries([{ date: "a", value: null }], "value")).toBeNull();
  });

  it("accepts a different date key", () => {
    expect(summarizeSeries([{ day: "d1", v: 1 }, { day: "d2", v: 2 }], "v", "day")).toMatchObject({ firstDate: "d1", lastDate: "d2" });
  });
});

describe("describeSeries", () => {
  it("writes one sentence with the subject, the period and the key values", () => {
    const text = describeSeries({ t, subject: "Cash balance", points: [{ date: "2025-01-01", v: 5 }, { date: "2025-06-01", v: 9 }, { date: "2025-07-01", v: 7 }], valueKey: "v", formatValue: money, formatDate: (d) => d });
    expect(text).toBe("Cash balance from 2025-01-01 to 2025-07-01: $5 at the start, $7 at the end, lowest $5, highest $9.");
  });

  it("is empty for an empty series", () => {
    expect(describeSeries({ t, subject: "x", points: [], valueKey: "v", formatValue: money, formatDate: String })).toBe("");
  });
});

describe("describeShares", () => {
  const rows = [{ name: "AAPL", weight: 50 }, { name: "MSFT", weight: 30 }, { name: "VWCE", weight: 15 }, { name: "CASH", weight: 5 }];
  const pct = (n) => `${n}%`;

  it("lists the largest slices with their share", () => {
    expect(describeShares({ t, rows, limit: 3, formatShare: pct })).toBe("AAPL 50%, MSFT 30%, VWCE 15%, and 1 more");
  });

  it("lists everything when it fits", () => {
    expect(describeShares({ t, rows: rows.slice(0, 2), limit: 3, formatShare: pct })).toBe("AAPL 50%, MSFT 30%");
  });

  it("sorts by share, largest first", () => {
    expect(describeShares({ t, rows: [...rows].reverse(), limit: 2, formatShare: pct })).toBe("AAPL 50%, MSFT 30%, and 2 more");
  });
});
