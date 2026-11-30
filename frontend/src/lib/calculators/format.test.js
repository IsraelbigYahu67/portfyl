import { czechDate, czechYears, czk, fieldText, percent } from "./format";
import { CALCULATORS_PREFIX, pagesUnderPrefix } from "./registryList";

const NBSP = " ";

describe("calculator text", () => {
  it("writes whole crowns with grouped thousands", () => {
    expect(czk(2456789.4)).toBe(`2${NBSP}456${NBSP}789${NBSP}Kč`);
    expect(czk(0)).toBe(`0${NBSP}Kč`);
    expect(czk(-1234.6)).toBe(`-1${NBSP}235${NBSP}Kč`);
    expect(czk(-0.2)).toBe(`0${NBSP}Kč`);
    expect(czk(NaN)).toBe("—");
  });

  it("writes percentages with a decimal comma", () => {
    expect(percent(7.25)).toBe(`7,25${NBSP}%`);
    expect(percent(6, 1)).toBe(`6,0${NBSP}%`);
    expect(percent(-3.456, 1)).toBe(`-3,5${NBSP}%`);
    expect(percent(0.001, 1)).toBe(`0,0${NBSP}%`);
    expect(percent(Infinity)).toBe("—");
  });

  it("writes dates, plural years and field defaults", () => {
    expect(czechDate("2022-01-17")).toBe(`17.${NBSP}1.${NBSP}2022`);
    expect([1, 2, 4, 5, 20].map(czechYears)).toEqual([`1${NBSP}rok`, `2${NBSP}roky`, `4${NBSP}roky`, `5${NBSP}let`, `20${NBSP}let`]);
    expect(fieldText(0.15)).toBe("0,15");
    expect(fieldText(100000)).toBe("100000");
  });
});

describe("pagesUnderPrefix", () => {
  const page = (path, extra = {}) => ({ path, language: "cs", title: path, description: path, ...extra });

  it("lists the Czech pages below the prefix in registry order, without the index itself", () => {
    const pages = [
      page("/jiny-clanek/"),
      page(`${CALCULATORS_PREFIX}b/`),
      page(CALCULATORS_PREFIX),
      page(`${CALCULATORS_PREFIX}a/`),
      page("/en/calculators/x/", { language: "en" }),
      page(`${CALCULATORS_PREFIX}skryta/`, { noindex: true }),
    ];
    expect(pagesUnderPrefix(pages).map((entry) => entry.path)).toEqual([`${CALCULATORS_PREFIX}b/`, `${CALCULATORS_PREFIX}a/`]);
  });

  it("returns an empty list when nothing is registered under the prefix", () => {
    expect(pagesUnderPrefix([page("/neco/")])).toEqual([]);
  });
});
