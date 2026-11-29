import { describe, expect, it } from "vitest";

import { CLAY_TOKENS } from "../../lib/themeTokens";
import cardImageSource from "./cardImage.js?raw";
import shareYearCardSource from "./ShareYearCard.jsx?raw";
import yearCardSource from "./yearCard.js?raw";
import {
  YEAR_CARD_SIZE,
  buildWeightRows,
  buildYearCardModel,
  buildYearCardSvg,
  countDividendPayouts,
  escapeXml,
  yearCardShareUrl,
  yearReturnPct,
} from "./yearCard";

const LABELS = {
  title: "My year in Portfyl",
  returnLabel: "Return in 2026",
  payoutsLabel: "Dividend payouts",
  weightsLabel: "Top holdings by weight",
  otherLabel: "Other",
  valueLabel: "Portfolio value",
  dividendsLabel: "Dividends received",
  note: "Not investment advice",
};

const HOLDINGS = [
  { ticker: "vwce", weight: 31.24, market_value: 987654, current_price: 123.45 },
  { ticker: "AAPL", weight: 18.5, market_value: 555111, current_price: 211.9 },
  { ticker: "MSFT", weight: 12.1, market_value: 111, current_price: 411.7 },
  { ticker: "CEZ", weight: 8.3 },
  { ticker: "NVDA", weight: 6.0 },
  { ticker: "KO", weight: 4.2 },
  { ticker: "TSLA", weight: 3.1 },
];

const parse = (svg) => new DOMParser().parseFromString(svg, "image/svg+xml");

describe("year card data", () => {
  it("builds the share link with the UTM convention of the plan", () => {
    expect(yearCardShareUrl(2026)).toBe("https://portfyl.com/?utm_source=share&utm_medium=card&utm_campaign=year-2026");
  });

  it("takes the year's return from the last point of the year-to-date series", () => {
    expect(yearReturnPct([{ pnl_pct: 1 }, { pnl_pct: 12.34 }])).toBe(12.34);
    expect(yearReturnPct([])).toBeNull();
    expect(yearReturnPct(undefined)).toBeNull();
    expect(yearReturnPct([{ pnl_pct: null }])).toBeNull();
  });

  it("counts paid dividend entries only, and says nothing when there is no forecast", () => {
    const forecast = {
      months: [
        { month: "Jan", entries: [{ status: "paid" }, { status: "paid" }, { status: "estimated" }] },
        { month: "Feb", entries: [] },
        { month: "Mar" },
        { month: "Apr", entries: [{ status: "paid" }] },
      ],
    };
    expect(countDividendPayouts(forecast)).toBe(3);
    expect(countDividendPayouts({ months: [] })).toBe(0);
    expect(countDividendPayouts(null)).toBeNull();
    expect(countDividendPayouts({})).toBeNull();
  });

  it("keeps the five biggest weights and folds the rest into Other", () => {
    const { holdings, other } = buildWeightRows(HOLDINGS);
    expect(holdings.map((row) => row.ticker)).toEqual(["VWCE", "AAPL", "MSFT", "CEZ", "NVDA"]);
    expect(other).toBeCloseTo(7.3);
  });

  it("has no Other row when everything fits, or the remainder is rounding noise", () => {
    expect(buildWeightRows(HOLDINGS.slice(0, 3)).other).toBeNull();
    expect(buildWeightRows([...HOLDINGS.slice(0, 5), { ticker: "X", weight: 0.2 }]).other).toBeNull();
  });

  it("drops rows without a positive finite weight", () => {
    const { holdings } = buildWeightRows([
      { ticker: "A", weight: 10 },
      { ticker: "B", weight: 0 },
      { ticker: "C", weight: -3 },
      { ticker: "D", weight: Number.NaN },
      { ticker: "", weight: 5 },
      null,
    ]);
    expect(holdings.map((row) => row.ticker)).toEqual(["A"]);
  });

  it("carries amounts only when they were passed in", () => {
    const base = { year: 2026, returnPct: 8.2, dividendCount: 12, holdings: HOLDINGS };
    expect(buildYearCardModel(base).amounts).toBeNull();
    expect(buildYearCardModel({ ...base, amounts: { value: null, dividends: null } }).amounts).toBeNull();
    expect(buildYearCardModel({ ...base, amounts: { value: "1 000 Kč", dividends: null } }).amounts).toEqual({ value: "1 000 Kč", dividends: null });
  });

  it("treats a zero or missing dividend count and a non-number return as not available", () => {
    const model = buildYearCardModel({ year: 2026, returnPct: undefined, dividendCount: 0, holdings: [] });
    expect(model.returnPct).toBeNull();
    expect(model.dividendCount).toBeNull();
  });

  it("escapes markup", () => {
    expect(escapeXml(`<a href="x">&'</a>`)).toBe("&lt;a href=&quot;x&quot;&gt;&amp;&apos;&lt;/a&gt;");
  });
});

describe("year card SVG", () => {
  const model = buildYearCardModel({ year: 2026, returnPct: 12.34, dividendCount: 14, holdings: HOLDINGS });

  it("is a well-formed 1080x1350 image", () => {
    const svg = buildYearCardSvg(model, LABELS);
    const doc = parse(svg);
    expect(doc.querySelector("parsererror")).toBeNull();
    const root = doc.documentElement;
    expect(root.getAttribute("width")).toBe(String(YEAR_CARD_SIZE.width));
    expect(root.getAttribute("height")).toBe(String(YEAR_CARD_SIZE.height));
    expect(root.getAttribute("viewBox")).toBe("0 0 1080 1350");
    expect(YEAR_CARD_SIZE).toEqual({ width: 1080, height: 1350 });
  });

  it("shows the return with a sign, the payouts, the weights, the logo word and the domain", () => {
    const svg = buildYearCardSvg(model, LABELS);
    for (const expected of ["+12.3%", "14", "VWCE", "31.2%", "AAPL", "Other", "7.3%", "Portfyl", "portfyl.com", "2026", "Not investment advice"]) {
      expect(svg).toContain(`>${expected}<`);
    }
  });

  it("shows a loss with a minus sign in the loss color, a gain in the gain color", () => {
    const loss = buildYearCardSvg(buildYearCardModel({ year: 2026, returnPct: -4.56, holdings: HOLDINGS }), LABELS);
    expect(loss).toContain(">-4.6%<");
    expect(loss).toContain(`fill="${CLAY_TOKENS.loss}"`);
    expect(buildYearCardSvg(model, LABELS)).toContain(`fill="${CLAY_TOKENS.gain}"`);
  });

  it("uses the organic series colors in order, and the neutral one for Other", () => {
    const svg = buildYearCardSvg(model, LABELS);
    CLAY_TOKENS.chart.slice(0, 5).forEach((color) => expect(svg).toContain(`fill="${color}"`));
    expect(svg).toContain(`fill="${CLAY_TOKENS.chart[7]}"`);
  });

  it("shows no amounts by default and never a price", () => {
    const svg = buildYearCardSvg(model, LABELS);
    expect(svg).not.toContain("Portfolio value");
    expect(svg).not.toContain("Dividends received");
    // No market value or quote of any holding leaks into the picture.
    for (const forbidden of ["987654", "123.45", "211.9", "411.7", "Kč", "$"]) expect(svg).not.toContain(forbidden);
  });

  it("shows amounts only when the model carries them", () => {
    const withAmounts = buildYearCardModel({
      year: 2026, returnPct: 12.34, dividendCount: 14, holdings: HOLDINGS,
      amounts: { value: "1 234 567 Kč", dividends: "12 345 Kč" },
    });
    const svg = buildYearCardSvg(withAmounts, LABELS);
    expect(svg).toContain(">Portfolio value<");
    expect(svg).toContain(">1 234 567 Kč<");
    expect(svg).toContain(">Dividends received<");
    expect(svg).toContain(">12 345 Kč<");
    expect(parse(svg).querySelector("parsererror")).toBeNull();
  });

  it("leaves unavailable numbers out instead of inventing them", () => {
    const svg = buildYearCardSvg(buildYearCardModel({ year: 2026, returnPct: null, dividendCount: null, holdings: HOLDINGS }), LABELS);
    expect(svg).toContain(">—<");
    expect(svg).not.toContain("Dividend payouts");
  });

  it("escapes tickers and labels", () => {
    const svg = buildYearCardSvg(
      buildYearCardModel({ year: 2026, returnPct: 1, holdings: [{ ticker: "A&B<", weight: 50 }] }),
      { ...LABELS, title: "Rock & <roll>" },
    );
    expect(parse(svg).querySelector("parsererror")).toBeNull();
    expect(svg).toContain("A&amp;B&lt;");
    expect(svg).toContain("Rock &amp; &lt;roll&gt;");
  });

  it("keeps every text at 32px or more and inside the card, even with amounts and many rows", () => {
    const full = buildYearCardModel({
      year: 2026, returnPct: 12.34, dividendCount: 14, holdings: HOLDINGS,
      amounts: { value: "1 234 567 Kč", dividends: "12 345 Kč" },
    });
    for (const svg of [buildYearCardSvg(model, LABELS), buildYearCardSvg(full, LABELS)]) {
      const texts = [...parse(svg).querySelectorAll("text")];
      expect(texts.length).toBeGreaterThan(8);
      for (const node of texts) {
        expect(Number(node.getAttribute("font-size"))).toBeGreaterThanOrEqual(32);
        expect(Number(node.getAttribute("y"))).toBeLessThanOrEqual(YEAR_CARD_SIZE.height - 40);
      }
      // No weight row runs into the footer line.
      const footerLine = [...parse(svg).querySelectorAll("rect")].find((rect) => rect.getAttribute("height") === "2" && Number(rect.getAttribute("y")) > 1000);
      expect(footerLine).toBeTruthy();
      const rowBars = [...parse(svg).querySelectorAll("rect")].filter((rect) => rect.getAttribute("height") === "30");
      for (const bar of rowBars) expect(Number(bar.getAttribute("y")) + 30).toBeLessThan(Number(footerLine.getAttribute("y")));
    }
  });

  it("folds the smallest holdings into Other when amounts leave less room", () => {
    const full = buildYearCardModel({
      year: 2026, returnPct: 12.34, dividendCount: 14, holdings: HOLDINGS,
      amounts: { value: "1 234 567 Kč", dividends: "12 345 Kč" },
    });
    const svg = buildYearCardSvg(full, LABELS);
    expect(svg).toContain(">VWCE<");
    expect(svg).not.toContain(">NVDA<");
    expect(svg).toContain(">Other<");
    // 7.3 (already Other) + 8.3 (CEZ) + 6.0 (NVDA)
    expect(svg).toContain(">21.6%<");
  });

  it("compresses a very long translation instead of letting it run off the card", () => {
    const svg = buildYearCardSvg(model, { ...LABELS, title: "Une année tout à fait remarquable sur Portfyl, vraiment longue" });
    expect(svg).toMatch(/textLength="/);
  });
});

describe("year card sources", () => {
  it("hardcode no hex colors (the palette comes from themeTokens)", () => {
    for (const source of [yearCardSource, cardImageSource, shareYearCardSource]) {
      expect(source).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    }
  });

  it("never touch cookies or browser storage", () => {
    for (const source of [yearCardSource, cardImageSource, shareYearCardSource]) {
      expect(source).not.toMatch(/document\.cookie|localStorage|sessionStorage|indexedDB/);
    }
  });
});
