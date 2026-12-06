import { describe, expect, it } from "vitest";

// Audit 162: a number field needs inputMode so a phone opens the right
// keyboard ("decimal" for amounts and prices, "numeric" for whole numbers)
// instead of the full text keyboard, and so it does not depend on type="number"
// (which also brings spinners and scroll-to-change). This reads every component
// source and fails for an <input type="number"> without inputMode.
const SOURCES = import.meta.glob(["../**/*.jsx", "!../**/*.test.jsx"], { query: "?raw", import: "default", eager: true });

// A JSX <input ...> element; "=>" inside an attribute must not end the tag.
const INPUT_TAG = /<input\b(?:[^>]|=>)*?\/?>/g;

describe("numeric inputs", () => {
  it("finds the inputs", () => {
    const tags = Object.values(SOURCES).flatMap((source) => source.match(INPUT_TAG) ?? []);
    expect(tags.length).toBeGreaterThan(20);
    expect(tags.some((tag) => /type="number"/.test(tag))).toBe(true);
  });

  it("sets inputMode on every <input type=\"number\">", () => {
    const missing = [];
    for (const [file, source] of Object.entries(SOURCES)) {
      for (const tag of source.match(INPUT_TAG) ?? []) {
        if (/type="number"/.test(tag) && !/inputMode=/.test(tag)) missing.push(`${file}: ${tag.replace(/\s+/g, " ").slice(0, 90)}`);
      }
    }
    expect(missing).toEqual([]);
  });
});
