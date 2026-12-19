import { describe, expect, it } from "vitest";

import { APP_LANGUAGES, SOURCE_LANGUAGE } from "./languages";

// The PEG tooltip describes the ratio and must not rate a stock (DirectCase,
// 2026-12-19): no "fairly valued / undervalued / overvalued" verdict, no rule of
// thumb. The English text is also the translation key in every dictionary.
const STOCK_DETAIL = import.meta.glob("../components/StockDetail.jsx", { query: "?raw", import: "default", eager: true });
const DICTIONARIES = import.meta.glob("./messages/*.js", { import: "default", eager: true });
const NEW_KEY = "Price/Earnings to Growth. P/E ÷ the expected annual earnings growth rate (in %). Puts P/E in the context of expected growth: a lower value means a lower price relative to that growth. It describes the price, it is not a recommendation, and it is only as good as the growth estimate.";
const VERDICT = /fairly valued|undervalued|overvalued|Rule of thumb/i;

describe("PEG tooltip", () => {
  it("is neutral in the component source", () => {
    const source = STOCK_DETAIL["../components/StockDetail.jsx"];
    expect(source).toContain(NEW_KEY);
    expect(source).not.toMatch(VERDICT);
  });

  it.each(APP_LANGUAGES.filter(({ code }) => code !== SOURCE_LANGUAGE).map(({ code }) => code))(
    "%s has the new key and no verdict key",
    (code) => {
      const dictionary = DICTIONARIES[`./messages/${code}.js`];
      expect(dictionary[NEW_KEY]?.trim()).toBeTruthy();
      expect(Object.keys(dictionary).filter((key) => key.startsWith("Price/Earnings to Growth") && VERDICT.test(key))).toEqual([]);
      expect(dictionary[NEW_KEY]).not.toMatch(/≈\s?1/);
    },
  );
});
