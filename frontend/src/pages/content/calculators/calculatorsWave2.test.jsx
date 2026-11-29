import { renderToString } from "react-dom/server";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import AnalyticsProvider from "../../../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../../../analytics/analyticsClient";
import { CONTENT_PAGES } from "../../../seo/pages";
import { DESCRIPTION_LIMITS, TITLE_LIMITS, normalizeContentPages } from "../../../seo/contentPages";
import { portfolioIncome } from "../../../lib/calculators/portfolioIncome";
import { currencyImpact } from "../../../lib/calculators/currencyImpact";
import { dividendReinvestment } from "../../../lib/calculators/dividendReinvestment";
import { czk, czechYears, percent } from "../../../lib/calculators/format";
import Renta from "../bodies/kalkulacka-renta";
import VlivKurzu from "../bodies/kalkulacka-vliv-kurzu";
import Reinvestice from "../bodies/kalkulacka-reinvestice-dividend";
import Index from "../bodies/kalkulacky";

// Testing Library collapses every kind of space (a non-breaking one too) to a plain space before matching.
const plain = (text) => text.replace(/ /g, " ");
const has = (expected) => (text) => text.includes(plain(expected));

const normalized = normalizeContentPages(CONTENT_PAGES);
const byPath = Object.fromEntries(normalized.map((page) => [page.path, page]));
const wave2Paths = ["/kalkulacky/renta/", "/kalkulacky/vliv-kurzu/", "/kalkulacky/reinvestice-dividend/"];
const wave2Pages = wave2Paths.map((path) => byPath[path]);

const RENTA_DEFAULT = { monthlySpending: 40000, withdrawalRatePct: 4, inflationPct: 2.5, returnPct: 5, years: 30 };
const FX_DEFAULT = { returnPct: 10, rateChangePct: -5, amount: 100000 };
const DIVIDEND_DEFAULT = { initial: 100000, yieldPct: 3, dividendGrowthPct: 5, priceGrowthPct: 4, years: 20, reinvest: true };

function renderWithAnalytics(Body, consent = "accepted") {
  const adapter = createMemoryAdapter();
  const view = render(
    <AnalyticsProvider initialConsent={consent} adapterFactory={() => adapter}>
      <Body />
    </AnalyticsProvider>,
  );
  return { adapter, ...view };
}

async function unlocked(Body, label) {
  const view = renderWithAnalytics(Body);
  const field = screen.getByLabelText(label);
  await waitFor(() => expect(field).not.toHaveAttribute("readonly"));
  return view;
}

describe("registered calculators 4-6", () => {
  it("are Czech, dated today, with a target query, a title and a description in range, and a unique title", () => {
    for (const page of wave2Pages) {
      expect(page).toBeDefined();
      expect(page.language).toBe("cs");
      expect(page.lastmod).toBe("2026-11-29");
      expect(page.targetQuery.length).toBeGreaterThan(10);
      expect(page.title.length).toBeGreaterThanOrEqual(TITLE_LIMITS[0]);
      expect(page.title.length).toBeLessThanOrEqual(TITLE_LIMITS[1]);
      expect(page.description.length).toBeGreaterThanOrEqual(DESCRIPTION_LIMITS[0]);
      expect(page.description.length).toBeLessThanOrEqual(DESCRIPTION_LIMITS[1]);
      expect(page.adviceNote).toBe(true);
      expect(`${page.title} ${page.description} ${page.heading}`).not.toMatch(/tax|daň|daní|daně|screener|options|opce|polymarket/i);
    }
    const titles = normalized.map((page) => page.title);
    expect(new Set(titles).size).toBe(titles.length);
    const descriptions = normalized.map((page) => page.description);
    expect(new Set(descriptions).size).toBe(descriptions.length);
  });

  it("puts the Czech index in the shared hreflang group and lists all six calculators", () => {
    expect(byPath["/kalkulacky/"].group).toBe("kalkulacky-index");
    const html = renderToString(<Index />);
    for (const path of wave2Paths) expect(html).toContain(`href="${path}"`);
    expect(byPath["/kalkulacky/"].description).toMatch(/úročení/);
    expect(byPath["/kalkulacky/"].description).toMatch(/reinvestice/);
  });
});

describe("prerendered worked examples 4-6 (no JavaScript, no browser globals)", () => {
  it("renta shows the required capital, a result sentence, a chart, a capital table and a per-year table", () => {
    const html = renderToString(<Renta />);
    const result = portfolioIncome(RENTA_DEFAULT);
    expect(html).toContain(czk(result.requiredCapital));
    expect(html).toContain(`vychází potřebný kapitál na ${czk(result.requiredCapital)}`);
    expect(html).toContain(`vydrží celý horizont ${czechYears(30)}`);
    expect(html).toContain("Toto je model s předpoklady, ne investiční rada ani doporučení.");
    // 1 header + 5 rates, and 1 header + 30 years.
    expect(html.match(/<tr>/g)).toHaveLength(6 + 31);
    expect(html).toContain("<svg");
    expect(html).toContain("var(--chart-1)");
    expect(html).not.toContain("var(--chart-2)");
    expect(html).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
  });

  it("vliv kurzu shows 4,5 % for 10 % and a 5 % fall in a sentence, with no table", () => {
    const html = renderToString(<VlivKurzu />);
    const result = currencyImpact(FX_DEFAULT);
    expect(html).toContain(`vynese v korunách ${percent(result.totalReturnPct, 1)}`);
    expect(html).toContain(percent(4.5, 1));
    expect(html).toContain(czk(104500));
    expect(html).not.toMatch(/dává samotná investice|Rozklad výnosu|Stejný výnos investice při jiné změně/);
    expect(html).toContain("Toto je model s předpoklady, ne investiční rada ani doporučení.");
    expect(html).not.toContain("<table");
    expect(html).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
  });

  it("reinvestice shows both paths in a sentence, a chart and a per-year table", () => {
    const html = renderToString(<Reinvestice />);
    const result = dividendReinvestment(DIVIDEND_DEFAULT);
    expect(html).toContain(czk(result.reinvested.value));
    expect(html).toContain(czk(result.plain.total));
    expect(html).toContain(`Reinvestice tak v tomto modelu přidá ${czk(result.extraFromReinvesting)}`);
    expect(html).toContain("Toto je model s předpoklady, ne investiční rada ani doporučení.");
    expect(html.match(/<tr>/g)).toHaveLength(21);
    expect(html).toContain("<svg");
    expect(html).toContain("var(--chart-1)");
    expect(html).toContain("var(--chart-2)");
    expect(html).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
  });

  it("every form field is read-only (or disabled) until the page runs in a browser", () => {
    for (const Body of [Renta, VlivKurzu, Reinvestice]) {
      const html = renderToString(<Body />);
      const inputs = html.match(/<input [^>]*>/g);
      expect(inputs.length).toBeGreaterThanOrEqual(3);
      for (const input of inputs) expect(input).toMatch(/readonly/i);
      for (const select of html.match(/<select [^>]*>/g) ?? []) expect(select).toMatch(/disabled/);
      expect(html).toMatch(/inputmode="decimal"/i);
    }
  });

  it("no page mentions the off-limits features, taxes or a market price", () => {
    for (const Body of [Renta, VlivKurzu, Reinvestice]) {
      const text = renderToString(<Body />).replace(/<[^>]*>/g, " ");
      expect(text).not.toMatch(/tax|daň|daní|daně|screener|options|opce|polymarket|bezpečn/i);
    }
  });
});

describe("renta in the browser", () => {
  it("recalculates when the horizon changes", async () => {
    await unlocked(Renta, "Horizont (počet let)");
    fireEvent.change(screen.getByLabelText("Horizont (počet let)"), { target: { value: "10" } });
    const expected = portfolioIncome({ ...RENTA_DEFAULT, years: 10 });
    expect(screen.getByText(has(`vydrží celý horizont ${czechYears(10)}`))).toBeInTheDocument();
    expect(screen.getByText(has(`zůstane ${czk(expected.endBalance)}`))).toBeInTheDocument();
    const tables = screen.getAllByRole("table");
    expect(within(tables[1]).getAllByRole("row")).toHaveLength(11);
  });

  it("says when the portfolio runs out and stops the table in that year", async () => {
    await unlocked(Renta, "Horizont (počet let)");
    fireEvent.change(screen.getByLabelText("Očekávaný výnos portfolia za rok (%)"), { target: { value: "0" } });
    fireEvent.change(screen.getByLabelText("Inflace za rok (%)"), { target: { value: "0" } });
    fireEvent.change(screen.getByLabelText("Míra výběru za rok (%)"), { target: { value: "5" } });
    const expected = portfolioIncome({ ...RENTA_DEFAULT, returnPct: 0, inflationPct: 0, withdrawalRatePct: 5 });
    expect(expected.depletedInYear).toBe(21);
    expect(screen.getByText(has("vyčerpalo v 21. roce"))).toBeInTheDocument();
    expect(within(screen.getAllByRole("table")[1]).getAllByRole("row")).toHaveLength(22);
  });

  it("handles a negative return and shows an error sentence and no tables for a zero withdrawal rate, then recovers", async () => {
    await unlocked(Renta, "Horizont (počet let)");
    fireEvent.change(screen.getByLabelText("Očekávaný výnos portfolia za rok (%)"), { target: { value: "-2,5" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    const rate = screen.getByLabelText("Míra výběru za rok (%)");
    fireEvent.change(rate, { target: { value: "0" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Míra výběru musí být číslo");
    expect(rate).toHaveAttribute("aria-invalid", "true");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    fireEvent.change(rate, { target: { value: "4" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getAllByRole("table")).toHaveLength(2);
  });
});

describe("vliv kurzu in the browser", () => {
  it("recalculates: 10 % with a 10 % rise gives 21 %", async () => {
    await unlocked(VlivKurzu, "Změna hodnoty cizí měny vůči koruně (%)");
    fireEvent.change(screen.getByLabelText("Změna hodnoty cizí měny vůči koruně (%)"), { target: { value: "10" } });
    expect(screen.getByText(has(`vynese v korunách ${percent(21, 1)}`))).toBeInTheDocument();
    expect(screen.getByText(has(`Z ${czk(100000)} se stane ${czk(121000)}`))).toBeInTheDocument();
  });

  it("handles a zero rate change and a negative return", async () => {
    await unlocked(VlivKurzu, "Změna hodnoty cizí měny vůči koruně (%)");
    fireEvent.change(screen.getByLabelText("Změna hodnoty cizí měny vůči koruně (%)"), { target: { value: "0" } });
    expect(screen.getByText(has(`vynese v korunách ${percent(10, 1)}`))).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Výnos investice v cizí měně (%)"), { target: { value: "-20" } });
    expect(screen.getByText(has(`vynese v korunách ${percent(-20, 1)}`))).toBeInTheDocument();
  });

  it("shows an error sentence and no result for text that is not a number, and for a rate fall of 100 %", async () => {
    await unlocked(VlivKurzu, "Změna hodnoty cizí měny vůči koruně (%)");
    const rate = screen.getByLabelText("Změna hodnoty cizí měny vůči koruně (%)");
    fireEvent.change(rate, { target: { value: "abc" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Změna kurzu musí být číslo");
    expect(rate).toHaveAttribute("aria-invalid", "true");
    expect(screen.queryByText(has("vynese v korunách"))).not.toBeInTheDocument();
    fireEvent.change(rate, { target: { value: "-100" } });
    expect(screen.getByRole("alert")).toBeInTheDocument();
    fireEvent.change(rate, { target: { value: "-5" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByText(has("vynese v korunách"))).toBeInTheDocument();
  });
});

describe("reinvestice in the browser", () => {
  it("switching to no reinvestment leads with the paid-out path and changes the headline figure", async () => {
    const { container } = await unlocked(Reinvestice, "Počet let");
    const figure = () => container.querySelector(".calc-figure-number").textContent;
    const result = dividendReinvestment(DIVIDEND_DEFAULT);
    expect(figure()).toBe(czk(result.reinvested.value));
    await waitFor(() => expect(screen.getByLabelText("Dividendy")).not.toBeDisabled());
    fireEvent.change(screen.getByLabelText("Dividendy"), { target: { value: "no" } });
    expect(figure()).toBe(czk(result.plain.total));
    expect(screen.getByText(has("Bez reinvestice bude hodnota portfolia"))).toBeInTheDocument();
  });

  it("recalculates when the years change, and a zero dividend yield makes reinvesting add nothing", async () => {
    await unlocked(Reinvestice, "Počet let");
    fireEvent.change(screen.getByLabelText("Počet let"), { target: { value: "5" } });
    expect(within(screen.getByRole("table")).getAllByRole("row")).toHaveLength(6);
    fireEvent.change(screen.getByLabelText("Dividendový výnos v prvním roce (%)"), { target: { value: "0" } });
    expect(screen.getByText(has(`Reinvestice tak v tomto modelu přidá ${czk(0)}`))).toBeInTheDocument();
  });

  it("handles negative growth, and shows an error for an unusable value, then recovers", async () => {
    await unlocked(Reinvestice, "Počet let");
    fireEvent.change(screen.getByLabelText("Růst ceny za rok (%)"), { target: { value: "-3" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    const years = screen.getByLabelText("Počet let");
    fireEvent.change(years, { target: { value: "0" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Počet let musí být celé číslo");
    expect(years).toHaveAttribute("aria-invalid", "true");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    fireEvent.change(years, { target: { value: "8" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
  });
});

describe("calculator_used analytics for calculators 4-6", () => {
  it("fires once per page view with the calculator key and language only, never a typed value", async () => {
    for (const [Body, key, label, value] of [
      [Renta, "portfolio-income", "Horizont (počet let)", "17"],
      [VlivKurzu, "currency-impact", "Investovaná částka (Kč)", "73000"],
      [Reinvestice, "dividend-reinvestment", "Počet let", "13"],
    ]) {
      const { adapter, unmount } = renderWithAnalytics(Body);
      const field = screen.getByLabelText(label);
      await waitFor(() => expect(field).not.toHaveAttribute("readonly"));
      await waitFor(() => expect(adapter.events).toEqual([]));
      fireEvent.change(field, { target: { value } });
      fireEvent.change(field, { target: { value: `${value}1` } });
      await waitFor(() => expect(adapter.events).toHaveLength(1));
      expect(adapter.events[0]).toEqual(["calculator_used", { calculator: key, language: "cs" }]);
      expect(JSON.stringify(adapter.events)).not.toContain(value);
      unmount();
    }
  });

  it("sends nothing before consent or after rejection, and the pages still work", async () => {
    for (const consent of ["pending", "rejected"]) {
      for (const [Body, label] of [[Renta, "Horizont (počet let)"], [VlivKurzu, "Investovaná částka (Kč)"], [Reinvestice, "Počet let"]]) {
        const { adapter, unmount } = renderWithAnalytics(Body, consent);
        const field = screen.getByLabelText(label);
        await waitFor(() => expect(field).not.toHaveAttribute("readonly"));
        fireEvent.change(field, { target: { value: "7" } });
        expect(screen.queryByRole("alert")).not.toBeInTheDocument();
        expect(document.querySelector(".calc-result")).not.toBeNull();
        await new Promise((resolve) => setTimeout(resolve, 20));
        expect(adapter.events).toEqual([]);
        unmount();
      }
    }
  });

  it("works without any analytics provider at all", async () => {
    render(<Renta />);
    const years = screen.getByLabelText("Horizont (počet let)");
    await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
    fireEvent.change(years, { target: { value: "3" } });
    expect(screen.getAllByRole("table")).toHaveLength(2);
  });
});
