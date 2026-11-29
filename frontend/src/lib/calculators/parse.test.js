import { parseDecimal, parseInteger } from "./parse";

describe("parseDecimal", () => {
  it("reads Czech and English decimals and ignores spaces", () => {
    expect(parseDecimal("1000")).toBe(1000);
    expect(parseDecimal("1 000,5")).toBe(1000.5);
    expect(parseDecimal("1 000,5")).toBe(1000.5);
    expect(parseDecimal("1000.5")).toBe(1000.5);
    expect(parseDecimal("-3")).toBe(-3);
    expect(parseDecimal("+7")).toBe(7);
    expect(parseDecimal(".5")).toBe(0.5);
    expect(parseDecimal("5.")).toBe(5);
    expect(parseDecimal(12)).toBe(12);
  });

  it("is NaN for anything that is not exactly one number", () => {
    for (const bad of ["", "  ", "abc", "1,2,3", "1.000,5", "1e5", "--1", "12 kč", "Infinity", null, undefined, {}, NaN, Infinity]) {
      expect(Number.isNaN(parseDecimal(bad)), String(bad)).toBe(true);
    }
  });
});

describe("parseInteger", () => {
  it("accepts whole numbers only", () => {
    expect(parseInteger("20")).toBe(20);
    expect(parseInteger("20,0")).toBe(20);
    expect(Number.isNaN(parseInteger("2,5"))).toBe(true);
    expect(Number.isNaN(parseInteger(""))).toBe(true);
  });
});
