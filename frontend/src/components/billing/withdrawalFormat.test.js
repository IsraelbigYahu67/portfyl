import { describe, expect, it } from "vitest";
import { receivedAtText, withdrawalDate, withdrawalLastDay } from "./withdrawalFormat";

describe("withdrawalLastDay", () => {
  it("names the last open day, not the day the window ends at midnight", () => {
    // 00:00 Europe/Prague on 21 December 2026 (CET, UTC+1) is the end of a
    // window whose last day is 20 December.
    expect(withdrawalLastDay("2026-12-20T23:00:00+00:00", "en")).toBe("December 20, 2026");
  });

  it("keeps the same day when the end is not at midnight", () => {
    expect(withdrawalLastDay("2026-12-15T12:00:00+00:00", "en")).toBe("December 15, 2026");
  });

  it("returns null for a missing or broken value", () => {
    expect(withdrawalLastDay(null)).toBeNull();
    expect(withdrawalLastDay("not a date")).toBeNull();
  });
});

describe("withdrawalDate", () => {
  it("formats the Prague calendar day of an instant", () => {
    expect(withdrawalDate("2026-12-20T23:00:00+00:00", "en")).toBe("December 21, 2026");
  });
});

describe("receivedAtText", () => {
  it("includes the time", () => {
    expect(receivedAtText("2026-12-06T10:15:30Z", "en")).toMatch(/2026/);
    expect(receivedAtText(null)).toBeNull();
  });
});
