import { afterEach, describe, expect, it } from "vitest";
import { dateLocale, formatDateTime, formatLongDate, formatShortDate, formatTableDate, setDateLanguage } from "./format";
import { APP_LANGUAGES } from "../i18n/languages";

// Audit 193: dates follow the app language instead of a hardcoded en-US.
describe("dates follow the app language", () => {
  afterEach(() => setDateLanguage("en"));

  it("keeps English as the default, like before", () => {
    expect(dateLocale()).toBe("en-US");
    expect(formatShortDate("2025-10-15")).toBe("Oct 15");
  });

  it("maps every app language to its own locale", () => {
    expect(APP_LANGUAGES.map(({ code }) => [code, dateLocale(code)])).toEqual([
      ["cs", "cs-CZ"], ["en", "en-US"], ["de", "de-DE"], ["fr", "fr-FR"], ["es", "es-ES"],
      ["it", "it-IT"], ["pt", "pt-PT"], ["pl", "pl-PL"], ["nl", "nl-NL"],
    ]);
    expect(dateLocale("xx")).toBe("en-US");
  });

  it("formats short, long and table dates in the active language", () => {
    setDateLanguage("cs");
    expect(formatShortDate("2025-10-15")).toBe("15. 10.");
    expect(formatLongDate("2025-10-15")).toBe("15. října 2025");
    expect(formatTableDate("2024-10-15", new Date(2025, 5, 1))).toBe("15. 10. 2024");
    setDateLanguage("de");
    expect(formatShortDate("2025-10-15")).toBe("15. Okt.");
    expect(formatLongDate("2025-10-15")).toBe("15. Oktober 2025");
  });

  it("formats date and time in the active language, keeping the timezone name", () => {
    setDateLanguage("cs");
    const text = formatDateTime("2025-10-15T12:30:00Z");
    expect(text).toMatch(/15\. 10\. 2025/);
    expect(text).not.toMatch(/Oct/);
    expect(text).toMatch(/\d{2}:\d{2}/);
  });

  it("lets a call pass its own locale", () => {
    setDateLanguage("cs");
    expect(formatShortDate("2025-10-15", { month: "short", day: "numeric" }, "en-US")).toBe("Oct 15");
  });

  it("keeps the last known language when given one that is not an app language", () => {
    setDateLanguage("cs");
    setDateLanguage("klingon");
    expect(dateLocale()).toBe("cs-CZ");
  });
});
