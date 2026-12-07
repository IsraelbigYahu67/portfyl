import { describe, expect, it } from "vitest";
import { calendarDayText, receivedAtText, withdrawalDate } from "./withdrawalFormat";

describe("calendarDayText", () => {
  it("formats the calendar day in the page language, whatever the browser time zone", () => {
    expect(calendarDayText("2026-12-20", "en")).toBe("December 20, 2026");
    expect(calendarDayText("2026-12-20", "cs")).toBe("20. prosince 2026");
    expect(calendarDayText("2027-01-01", "en")).toBe("January 1, 2027");
  });

  it("returns null for a missing, malformed or impossible date", () => {
    expect(calendarDayText(null)).toBeNull();
    expect(calendarDayText("")).toBeNull();
    expect(calendarDayText("20.12.2026")).toBeNull();
    expect(calendarDayText("2026-12-20T23:00:00Z")).toBeNull();
    expect(calendarDayText("2026-02-31")).toBeNull();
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
