import { renderToStaticMarkup, renderToString } from "react-dom/server";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import AnalyticsProvider from "../../../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../../../analytics/analyticsClient";
import { CONTENT_PAGES } from "../../../seo/pages";
import { DESCRIPTION_LIMITS, TITLE_LIMITS, languagePathsFor, normalizeContentPages } from "../../../seo/contentPages";
import { PUBLIC_PAGES, alternatesFor, headTags, sitemapXml } from "../../../seo/publicPages";
import { compoundInterest } from "../../../lib/calculators/compoundInterest";
import { feeImpact } from "../../../lib/calculators/feeImpact";
import { czkEn, englishDate, percentEn, yearsEn } from "../../../lib/calculators/formatEn";
import { normalizeEnglishNumber, parseDecimalEn, parseIntegerEn } from "../../../lib/calculators/parseEn";
import ContentPage from "../ContentPage";
import Compound from "../bodies/calculator-compound-interest";
import Fee from "../bodies/calculator-fee-impact";
import Xirr from "../bodies/calculator-xirr";
import Index from "../bodies/calculators";

const normalized = normalizeContentPages(CONTENT_PAGES);
const englishPages = normalized.filter((page) => page.path.startsWith("/en/calculators/"));
const byPath = Object.fromEntries(englishPages.map((page) => [page.path, page]));
const BODIES = [
  ["/en/calculators/compound-interest/", Compound],
  ["/en/calculators/fee-impact/", Fee],
  ["/en/calculators/xirr/", Xirr],
  ["/en/calculators/", Index],
];

// Testing Library collapses every kind of space (a non-breaking one too) to a plain space before matching.
const plain = (text) => text.replace(/ /g, " ");
const has = (expected) => (text) => text.includes(plain(expected));

function renderWithAnalytics(Body, consent = "accepted") {
  const adapter = createMemoryAdapter();
  const view = render(
    <AnalyticsProvider initialConsent={consent} adapterFactory={() => adapter}>
      <Body />
    </AnalyticsProvider>,
  );
  return { adapter, ...view };
}

// The layout's footer needs an analytics provider, as it has in the real app.
function inLayout(page, Body) {
  return renderToStaticMarkup(
    <AnalyticsProvider initialConsent="pending" adapterFactory={() => createMemoryAdapter()}>
      <ContentPage page={page} languagePaths={languagePathsFor(page, normalized)} signupOpen={false}><Body /></ContentPage>
    </AnalyticsProvider>,
  );
}

describe("English number text", () => {
  it("formats crowns, percentages, years and dates the English way", () => {
    expect(czkEn(2456789.4)).toBe("CZK 2,456,789");
    expect(czkEn(-1234)).toBe("−CZK 1,234");
    expect(czkEn(0)).toBe("CZK 0");
    expect(czkEn(NaN)).toBe("—");
    expect(percentEn(7.25)).toBe("7.25%");
    expect(percentEn(6, 1)).toBe("6.0%");
    expect(percentEn(-2.5, 1)).toBe("−2.5%");
    expect(yearsEn(1)).toBe("1 year");
    expect(yearsEn(20)).toBe("20 years");
    expect(englishDate("2022-01-17")).toBe("17 Jan 2022");
  });

  it("reads a thousands comma as grouping and a lone comma as a decimal comma", () => {
    expect(parseDecimalEn("100,000")).toBe(100000);
    expect(parseDecimalEn("1,250,000.5")).toBe(1250000.5);
    expect(parseDecimalEn("1 000.5")).toBe(1000.5);
    expect(parseDecimalEn("6.5")).toBe(6.5);
    expect(parseDecimalEn("6,5")).toBe(6.5);
    expect(parseDecimalEn("-2.5")).toBe(-2.5);
    expect(parseDecimalEn("")).toBeNaN();
    expect(parseDecimalEn("abc")).toBeNaN();
    expect(parseDecimalEn("1,000,5")).toBeNaN();
    expect(parseIntegerEn("20")).toBe(20);
    expect(parseIntegerEn("2.5")).toBeNaN();
    expect(normalizeEnglishNumber("20,000")).toBe("20000");
  });
});

describe("registered English calculator pages", () => {
  it("registers three calculators and an index in English, dated today, each with a target query", () => {
    expect(englishPages.map((page) => page.path)).toEqual([
      "/en/calculators/compound-interest/", "/en/calculators/fee-impact/", "/en/calculators/xirr/", "/en/calculators/",
    ]);
    for (const page of englishPages) {
      expect(page.language).toBe("en");
      expect(page.lastmod).toBe("2026-11-29");
      expect(page.targetQuery.length).toBeGreaterThan(10);
      expect(page.title.length).toBeGreaterThanOrEqual(TITLE_LIMITS[0]);
      expect(page.title.length).toBeLessThanOrEqual(TITLE_LIMITS[1]);
      expect(page.description.length).toBeGreaterThanOrEqual(DESCRIPTION_LIMITS[0]);
      expect(page.description.length).toBeLessThanOrEqual(DESCRIPTION_LIMITS[1]);
      expect(`${page.title} ${page.description} ${page.heading}`).not.toMatch(/tax report|screener|options|polymarket/i);
    }
    expect(new Set(normalized.map((page) => page.title)).size).toBe(normalized.length);
    expect(new Set(normalized.map((page) => page.description)).size).toBe(normalized.length);
  });

  it("keeps the advice note on the calculators and drops it on the plain index", () => {
    expect(byPath["/en/calculators/compound-interest/"].adviceNote).toBe(true);
    expect(byPath["/en/calculators/fee-impact/"].adviceNote).toBe(true);
    expect(byPath["/en/calculators/xirr/"].adviceNote).toBe(true);
    expect(byPath["/en/calculators/"].adviceNote).toBe(false);
  });
});

describe("hreflang groups between the Czech and English calculators", () => {
  const pairs = [
    ["/kalkulacky/slozene-uroceni/", "/en/calculators/compound-interest/", "kalkulacka-slozene-uroceni"],
    ["/kalkulacky/dopad-poplatku/", "/en/calculators/fee-impact/", "kalkulacka-dopad-poplatku"],
    ["/kalkulacky/xirr/", "/en/calculators/xirr/", "kalkulacka-xirr"],
  ];
  const publicByPath = (path) => PUBLIC_PAGES.find((page) => page.path === path);

  it.each(pairs)("%s and %s share the group %s", (czech, english, group) => {
    const cs = normalized.find((page) => page.path === czech);
    const en = normalized.find((page) => page.path === english);
    expect(cs.group).toBe(group);
    expect(en.group).toBe(group);
    expect(languagePathsFor(cs, normalized)).toMatchObject({ cs: czech, en: english, de: "/de/" });
    expect(languagePathsFor(en, normalized)).toMatchObject({ cs: czech, en: english, de: "/de/" });
  });

  it.each(pairs)("%s: hreflang lists both versions and points x-default at English", (czech, english) => {
    const origin = "https://portfyl.com";
    for (const path of [czech, english]) {
      const alternates = alternatesFor(publicByPath(path));
      expect(alternates).toEqual([
        { hreflang: "cs", href: `${origin}${czech}` },
        { hreflang: "en", href: `${origin}${english}` },
        { hreflang: "x-default", href: `${origin}${english}` },
      ]);
    }
    const head = headTags(publicByPath(english));
    expect(head).toContain(`<link rel="alternate" hreflang="cs" href="${origin}${czech}" />`);
    expect(head).toContain(`<link rel="alternate" hreflang="x-default" href="${origin}${english}" />`);
    expect(sitemapXml(PUBLIC_PAGES)).toContain(`<loc>${origin}${english}</loc>`);
  });

  it("the English index has its own hreflang group, ready for the Czech index to join", () => {
    expect(byPath["/en/calculators/"].group).toBe("kalkulacky-index");
    expect(languagePathsFor(byPath["/en/calculators/"], normalized).en).toBe("/en/calculators/");
  });

  it("the language links of an English calculator page lead to the Czech version", () => {
    const page = byPath["/en/calculators/xirr/"];
    const html = inLayout(page, Xirr);
    expect(html).toContain('href="/kalkulacky/xirr/"');
    expect(html).toContain("Not investment advice.");
    expect(html).toMatch(/Updated <time dateTime="2026-11-29">29 November 2026<\/time>/);
  });
});

describe("prerendered English worked examples (no JavaScript, no browser globals)", () => {
  it("every English body renders one set of text, no h1 (the layout owns it) and no forbidden product names", () => {
    for (const [, Body] of BODIES) {
      const html = renderToStaticMarkup(<Body />);
      expect(html).not.toContain("<h1");
      expect(html).not.toMatch(/tax report|screener|options|polymarket/i);
      expect(html).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    }
  });

  it("each English page renders inside the layout with exactly one h1", () => {
    for (const [path, Body] of BODIES) {
      const page = byPath[path];
      const html = inLayout(page, Body);
      expect(html.match(/<h1[ >]/g)).toHaveLength(1);
      expect(html).toContain(`<h1>${page.heading}</h1>`);
    }
  });

  it("compound interest shows the default result in a sentence, a chart and a per-year table", () => {
    const html = renderToString(<Compound />);
    const result = compoundInterest({ initial: 100000, deposit: 5000, frequency: "monthly", years: 20, annualReturnPct: 6 });
    expect(html).toContain(czkEn(result.finalValue));
    expect(html).toMatch(/you would have CZK(&nbsp;| )[\d,]+ after 20(&nbsp;| )years/);
    expect(html.match(/<tr>/g)).toHaveLength(21);
    expect(html).toContain("<svg");
    expect(html).toContain("var(--chart-1)");
    expect(html).toContain("var(--chart-2)");
  });

  it("fee impact shows what 20 years of fees cost, and both paths in a table", () => {
    const html = renderToString(<Fee />);
    const result = feeImpact({ initial: 100000, monthlyDeposit: 5000, years: 20, grossReturnPct: 6, terPct: 0.4, platformFeePct: 0.2, fxFeePct: 0.15 });
    expect(html).toContain(`cost you ${czkEn(result.lost)}`);
    expect(html).toContain(czkEn(result.finalWithoutFees));
    expect(html.match(/<tr>/g)).toHaveLength(21);
  });

  it("xirr shows a rate for the made-up deposits and lists the entered rows", () => {
    const html = renderToString(<Xirr />);
    expect(html).toMatch(/The yearly return \(XIRR\) of these deposits is 6\.6%/);
    expect(html).toContain("Account value");
    expect(html.match(/<tr>/g)).toHaveLength(6);
  });

  it("states that amounts are in Czech koruna on every calculator", () => {
    for (const Body of [Compound, Fee, Xirr, Index]) {
      expect(renderToStaticMarkup(<Body />)).toMatch(/Czech koruna \(CZK\)/);
    }
  });

  it("every form field is read-only (or disabled) until the page runs in a browser", () => {
    for (const Body of [Compound, Fee, Xirr]) {
      const html = renderToString(<Body />);
      const inputs = html.match(/<input [^>]*>/g);
      expect(inputs.length).toBeGreaterThan(3);
      for (const input of inputs) expect(input).toMatch(/readonly/i);
      for (const select of html.match(/<select [^>]*>/g) ?? []) expect(select).toMatch(/disabled/);
    }
  });

  it("the English index lists exactly the three English calculators from the registry, linking each", () => {
    const html = renderToString(<Index />);
    const calculators = englishPages.filter((page) => page.path !== "/en/calculators/");
    expect(calculators).toHaveLength(3);
    for (const page of calculators) {
      expect(html).toContain(`href="${page.path}"`);
      expect(html).toContain(page.description.replace(/'/g, "&#x27;"));
    }
    expect(html).not.toContain('href="/en/calculators/"');
    expect(html).not.toContain('href="/kalkulacky/');
    expect(html.match(/<li>/g)).toHaveLength(3);
  });
});

describe("English calculators in the browser", () => {
  it("compound interest recalculates, reads '100,000' as one hundred thousand and recovers from an error", async () => {
    renderWithAnalytics(Compound);
    const years = screen.getByLabelText("Number of years");
    await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
    fireEvent.change(years, { target: { value: "10" } });
    fireEvent.change(screen.getByLabelText("Starting amount (CZK)"), { target: { value: "100,000" } });
    const expected = compoundInterest({ initial: 100000, deposit: 5000, frequency: "monthly", years: 10, annualReturnPct: 6 });
    expect(screen.getAllByText(has(`you would have ${czkEn(expected.finalValue)} after 10 years`)).length).toBeGreaterThan(0);
    expect(within(screen.getByRole("table")).getAllByRole("row")).toHaveLength(11);
    fireEvent.change(years, { target: { value: "0" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Please check your input. The number of years must be a whole number");
    expect(years).toHaveAttribute("aria-invalid", "true");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    fireEvent.change(years, { target: { value: "5" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("fee impact: a zero-fee input loses nothing", async () => {
    renderWithAnalytics(Fee);
    const ter = screen.getByLabelText("Fund fee (TER) per year (%)");
    await waitFor(() => expect(ter).not.toHaveAttribute("readonly"));
    for (const label of ["Fund fee (TER) per year (%)", "Platform fee per year (%)", "Currency conversion fee (%)"]) {
      fireEvent.change(screen.getByLabelText(label), { target: { value: "0" } });
    }
    expect(screen.getByText(has(`cost you ${czkEn(0)}`))).toBeInTheDocument();
  });

  it("xirr: reads English amounts, shows an error when every row is a withdrawal, and names a bad row", async () => {
    renderWithAnalytics(Xirr);
    await waitFor(() => expect(screen.getByLabelText("Amount (deposit 1, CZK)")).not.toHaveAttribute("readonly"));
    fireEvent.change(screen.getByLabelText("Amount (deposit 1, CZK)"), { target: { value: "100,000" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByText(/The yearly return \(XIRR\) of these deposits is 6\.6%/)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Amount (deposit 2, CZK)"), { target: { value: "abc" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Deposit 2");
    fireEvent.change(screen.getByLabelText("Amount (deposit 2, CZK)"), { target: { value: "20000" } });
    for (let row = 1; row <= 4; row += 1) {
      const field = screen.getByLabelText(`Amount (deposit ${row}, CZK)`);
      fireEvent.change(field, { target: { value: `-${field.value}` } });
    }
    expect(screen.getByRole("alert")).toHaveTextContent("The yearly return cannot be determined");
    expect(screen.queryByText(/The yearly return \(XIRR\)/)).not.toBeInTheDocument();
  });

  it("xirr: adds and removes deposit rows", async () => {
    renderWithAnalytics(Xirr);
    await waitFor(() => expect(screen.getByLabelText("Amount (deposit 1, CZK)")).not.toHaveAttribute("readonly"));
    fireEvent.click(screen.getByRole("button", { name: "Add a deposit" }));
    expect(screen.getByLabelText("Amount (deposit 5, CZK)")).toHaveValue("");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Remove deposit 5" }));
    expect(screen.queryByLabelText("Amount (deposit 5, CZK)")).not.toBeInTheDocument();
  });
});

describe("calculator_used analytics on the English pages", () => {
  it("fires once per page view with the calculator key and language 'en', never the typed values", async () => {
    for (const [Body, key, label] of [[Compound, "compound-interest", "Number of years"], [Fee, "fee-impact", "Number of years"], [Xirr, "xirr", "Amount (deposit 1, CZK)"]]) {
      const { adapter, unmount } = renderWithAnalytics(Body);
      const field = screen.getByLabelText(label);
      await waitFor(() => expect(field).not.toHaveAttribute("readonly"));
      fireEvent.change(field, { target: { value: "7" } });
      fireEvent.change(field, { target: { value: "8" } });
      await waitFor(() => expect(adapter.events).toHaveLength(1));
      expect(adapter.events[0]).toEqual(["calculator_used", { calculator: key, language: "en" }]);
      unmount();
    }
  });

  it("sends nothing without consent, and the page still works", async () => {
    const { adapter } = renderWithAnalytics(Compound, "pending");
    const years = screen.getByLabelText("Number of years");
    await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
    fireEvent.change(years, { target: { value: "7" } });
    expect(screen.getByRole("table")).toBeInTheDocument();
    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(adapter.events).toEqual([]);
  });
});
