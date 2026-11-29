import { readFile } from "node:fs/promises";
import { renderToString } from "react-dom/server";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import AnalyticsProvider from "../../../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../../../analytics/analyticsClient";
import { sourcePath } from "../../../test/sourcePath";
import { CONTENT_PAGES } from "../../../seo/pages";
import { DESCRIPTION_LIMITS, TITLE_LIMITS, normalizeContentPages } from "../../../seo/contentPages";
import { compoundInterest } from "../../../lib/calculators/compoundInterest";
import { feeImpact } from "../../../lib/calculators/feeImpact";
import { czk } from "../../../lib/calculators/format";
import Compound from "../bodies/kalkulacka-slozene-uroceni";
import Fee from "../bodies/kalkulacka-dopad-poplatku";
import Xirr from "../bodies/kalkulacka-xirr";
import Index from "../bodies/kalkulacky";

// Testing Library collapses every kind of space (a non-breaking one too) to a plain space before matching.
const plain = (text) => text.replace(/ /g, " ");
const has = (expected) => (text) => text.includes(plain(expected));

const normalized = normalizeContentPages(CONTENT_PAGES);
const calculatorPages = normalized.filter((page) => page.path.startsWith("/kalkulacky/"));

function renderWithAnalytics(Body, consent = "accepted") {
  const adapter = createMemoryAdapter();
  const view = render(
    <AnalyticsProvider initialConsent={consent} adapterFactory={() => adapter}>
      <Body />
    </AnalyticsProvider>,
  );
  return { adapter, ...view };
}

describe("registered calculator pages", () => {
  it("registers the index and the Czech calculators, dated today, each with a target query", () => {
    expect(calculatorPages.filter((page) => page.language === "cs").map((page) => page.path)).toEqual([
      "/kalkulacky/slozene-uroceni/", "/kalkulacky/dopad-poplatku/", "/kalkulacky/xirr/", "/kalkulacky/",
      "/kalkulacky/renta/", "/kalkulacky/vliv-kurzu/", "/kalkulacky/reinvestice-dividend/",
    ]);
    for (const page of calculatorPages) {
      expect(page.language).toBe("cs");
      expect(page.lastmod).toBe("2026-11-29");
      expect(page.targetQuery.length).toBeGreaterThan(10);
      expect(page.title.length).toBeGreaterThanOrEqual(TITLE_LIMITS[0]);
      expect(page.title.length).toBeLessThanOrEqual(TITLE_LIMITS[1]);
      expect(page.description.length).toBeGreaterThanOrEqual(DESCRIPTION_LIMITS[0]);
      expect(page.description.length).toBeLessThanOrEqual(DESCRIPTION_LIMITS[1]);
      expect(`${page.title} ${page.description} ${page.heading}`).not.toMatch(/tax|daň|daní|screener|options|opce/i);
    }
    expect(new Set(calculatorPages.map((page) => page.title)).size).toBe(calculatorPages.length);
  });

  it("keeps the advice note on the calculators and drops it on the plain index", () => {
    const byPath = Object.fromEntries(calculatorPages.map((page) => [page.path, page]));
    expect(byPath["/kalkulacky/xirr/"].adviceNote).toBe(true);
    expect(byPath["/kalkulacky/slozene-uroceni/"].adviceNote).toBe(true);
    expect(byPath["/kalkulacky/dopad-poplatku/"].adviceNote).toBe(true);
    expect(byPath["/kalkulacky/"].adviceNote).toBe(false);
  });
});

describe("prerendered worked examples (no JavaScript, no browser globals)", () => {
  it("compound interest shows the default result in a sentence, a chart and a per-year table", () => {
    const html = renderToString(<Compound />);
    const result = compoundInterest({ initial: 100000, deposit: 5000, frequency: "monthly", years: 20, annualReturnPct: 6 });
    expect(html).toContain(czk(result.finalValue));
    expect(html).toMatch(/budete mít za 20 let/);
    expect(html.match(/<tr>/g)).toHaveLength(21);
    expect(html).toContain("<svg");
    expect(html).toContain("var(--chart-1)");
    expect(html).toContain("var(--chart-2)");
    expect(html).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
  });

  it("fee impact shows what 20 years of fees cost, and both paths in a table", () => {
    const html = renderToString(<Fee />);
    const result = feeImpact({ initial: 100000, monthlyDeposit: 5000, years: 20, grossReturnPct: 6, terPct: 0.4, platformFeePct: 0.2, fxFeePct: 0.15 });
    expect(html).toContain(`přijdete o ${czk(result.lost)}`);
    expect(html).toContain(czk(result.finalWithoutFees));
    expect(html.match(/<tr>/g)).toHaveLength(21);
  });

  it("xirr shows a rate for the made-up deposits and lists the entered rows", () => {
    const html = renderToString(<Xirr />);
    expect(html).toMatch(/Roční výnos \(XIRR\) z těchto vkladů je 6,6 %/);
    expect(html).toContain("Hodnota účtu");
    expect(html.match(/<tr>/g)).toHaveLength(6);
  });

  it("every form field is read-only (or disabled) until the page runs in a browser", () => {
    for (const Body of [Compound, Fee, Xirr]) {
      const html = renderToString(<Body />);
      const inputs = html.match(/<input [^>]*>/g);
      expect(inputs.length).toBeGreaterThan(3);
      for (const input of inputs) expect(input).toMatch(/readonly/i);
      for (const select of html.match(/<select [^>]*>/g) ?? []) expect(select).toMatch(/disabled/);
      expect(html).toMatch(/inputmode="decimal"/i);
    }
  });

  it("the index page lists exactly the calculators registered under /kalkulacky/", () => {
    const html = renderToString(<Index />);
    for (const page of calculatorPages) {
      if (page.path === "/kalkulacky/") expect(html).not.toContain(`href="${page.path}"`);
      else expect(html).toContain(`href="${page.path}"`);
    }
    expect(html.match(/<li>/g)).toHaveLength(6);
  });
});

describe("compound interest in the browser", () => {
  it("becomes editable after mount and recalculates when a field changes", async () => {
    renderWithAnalytics(Compound);
    const years = screen.getByLabelText("Počet let");
    await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
    fireEvent.change(years, { target: { value: "10" } });
    const expected = compoundInterest({ initial: 100000, deposit: 5000, frequency: "monthly", years: 10, annualReturnPct: 6 });
    expect(screen.getAllByText(has(`budete mít za 10 let ${czk(expected.finalValue)}`)).length).toBeGreaterThan(0);
    expect(within(screen.getByRole("table")).getAllByRole("row")).toHaveLength(11);
    fireEvent.change(screen.getByLabelText("Jak často vkládáte"), { target: { value: "yearly" } });
    expect(screen.getByText(has("vkladu 5 000 Kč ročně"))).toBeInTheDocument();
  });

  it("shows an error sentence and no table for an unusable value, and recovers", async () => {
    renderWithAnalytics(Compound);
    const years = screen.getByLabelText("Počet let");
    await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
    fireEvent.change(years, { target: { value: "0" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Počet let musí být celé číslo");
    expect(years).toHaveAttribute("aria-invalid", "true");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    fireEvent.change(years, { target: { value: "5" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
  });

  it("accepts a decimal comma and handles a zero and a negative return", async () => {
    renderWithAnalytics(Compound);
    const rate = screen.getByLabelText("Očekávaný výnos za rok (%)");
    await waitFor(() => expect(rate).not.toHaveAttribute("readonly"));
    fireEvent.change(rate, { target: { value: "0" } });
    expect(screen.getByText(has(`budete mít za 20 let ${czk(100000 + 5000 * 240)}`))).toBeInTheDocument();
    fireEvent.change(rate, { target: { value: "-2,5" } });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByText("Ztráta oproti vkladům")).toBeInTheDocument();
  });
});

describe("fee impact in the browser", () => {
  it("recalculates, and a zero-fee input loses nothing", async () => {
    renderWithAnalytics(Fee);
    const ter = screen.getByLabelText("Poplatek fondu TER za rok (%)");
    await waitFor(() => expect(ter).not.toHaveAttribute("readonly"));
    for (const label of ["Poplatek fondu TER za rok (%)", "Poplatek platformy za rok (%)", "Poplatek za přeměnu měny (%)"]) {
      fireEvent.change(screen.getByLabelText(label), { target: { value: "0" } });
    }
    expect(screen.getByText(has(`přijdete o ${czk(0)}`))).toBeInTheDocument();
  });
});

describe("xirr in the browser", () => {
  const unlock = async () => {
    const view = renderWithAnalytics(Xirr);
    await waitFor(() => expect(screen.getByLabelText("Částka (vklad 1, Kč)")).not.toHaveAttribute("readonly"));
    return view;
  };

  it("shows an error, never a rate, when every row is a withdrawal", async () => {
    await unlock();
    for (let row = 1; row <= 4; row += 1) {
      const field = screen.getByLabelText(`Částka (vklad ${row}, Kč)`);
      fireEvent.change(field, { target: { value: `-${field.value}` } });
    }
    expect(screen.getByRole("alert")).toHaveTextContent("Roční výnos nejde určit");
    expect(screen.queryByText(/Roční výnos \(XIRR\)/)).not.toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("names the row with an unreadable date or amount", async () => {
    await unlock();
    fireEvent.change(screen.getByLabelText("Částka (vklad 2, Kč)"), { target: { value: "abc" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Vklad 2");
    expect(screen.getByLabelText("Částka (vklad 2, Kč)")).toHaveAttribute("aria-invalid", "true");
  });

  it("adds and removes deposit rows, and skips an empty row", async () => {
    await unlock();
    fireEvent.click(screen.getByRole("button", { name: "Přidat vklad" }));
    expect(screen.getByLabelText("Částka (vklad 5, Kč)")).toHaveValue("");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Odebrat vklad 5" }));
    expect(screen.queryByLabelText("Částka (vklad 5, Kč)")).not.toBeInTheDocument();
    for (let row = 4; row >= 2; row -= 1) fireEvent.click(screen.getByRole("button", { name: `Odebrat vklad ${row}` }));
    expect(screen.getByRole("button", { name: "Odebrat vklad 1" })).toBeDisabled();
  });

  it("reports a value date before the last deposit", async () => {
    await unlock();
    fireEvent.change(screen.getByLabelText("Datum hodnoty účtu"), { target: { value: "2022-01-01" } });
    expect(screen.getByRole("alert")).toHaveTextContent("Datum hodnoty účtu nesmí být dřív");
  });
});

describe("calculator_used analytics", () => {
  it("fires once per page view after the first change, with the calculator and language only", async () => {
    const { adapter } = renderWithAnalytics(Compound);
    const years = screen.getByLabelText("Počet let");
    await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
    await waitFor(() => expect(adapter.events).toEqual([]));
    fireEvent.change(years, { target: { value: "12" } });
    fireEvent.change(years, { target: { value: "13" } });
    fireEvent.change(screen.getByLabelText("Počáteční vklad (Kč)"), { target: { value: "250000" } });
    await waitFor(() => expect(adapter.events).toHaveLength(1));
    expect(adapter.events[0]).toEqual(["calculator_used", { calculator: "compound-interest", language: "cs" }]);
    expect(JSON.stringify(adapter.events)).not.toMatch(/250000|12|13/);
  });

  it("names its own calculator on each page", async () => {
    for (const [Body, key, label] of [[Fee, "fee-impact", "Počet let"], [Xirr, "xirr", "Částka (vklad 1, Kč)"]]) {
      const { adapter, unmount } = renderWithAnalytics(Body);
      const field = screen.getByLabelText(label);
      await waitFor(() => expect(field).not.toHaveAttribute("readonly"));
      fireEvent.change(field, { target: { value: "5" } });
      await waitFor(() => expect(adapter.events).toHaveLength(1));
      expect(adapter.events[0]).toEqual(["calculator_used", { calculator: key, language: "cs" }]);
      unmount();
    }
  });

  it("sends nothing before consent or after rejection, and the page still works", async () => {
    for (const consent of ["pending", "rejected"]) {
      const { adapter, unmount } = renderWithAnalytics(Compound, consent);
      const years = screen.getByLabelText("Počet let");
      await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
      fireEvent.change(years, { target: { value: "7" } });
      expect(screen.getByRole("table")).toBeInTheDocument();
      await new Promise((resolve) => setTimeout(resolve, 20));
      expect(adapter.events).toEqual([]);
      unmount();
    }
  });

  it("works without any analytics provider at all", async () => {
    render(<Compound />);
    const years = screen.getByLabelText("Počet let");
    await waitFor(() => expect(years).not.toHaveAttribute("readonly"));
    fireEvent.change(years, { target: { value: "3" } });
    expect(screen.getByRole("table")).toBeInTheDocument();
  });
});

describe("Calculator.css", () => {
  const css = () => readFile(sourcePath(new URL("./Calculator.css", import.meta.url)), "utf-8");

  it("holds no hex color: colors come from the Clay tokens", async () => {
    expect((await css()).match(/#[0-9a-fA-F]{3,8}\b/g)).toBeNull();
  });

  it("keeps every declared font-size at or above the 12px readability floor", async () => {
    const sizes = [...(await css()).matchAll(/font-size:\s*(\d+(?:\.\d+)?)(px|rem)/g)].map(([, n, unit]) => (unit === "rem" ? Number(n) * 16 : Number(n)));
    expect(sizes.length).toBeGreaterThan(0);
    expect(sizes.filter((size) => size < 12)).toEqual([]);
  });

  it("makes the fields at least 44px tall with 16px text", async () => {
    expect(await css()).toMatch(/min-height:\s*48px/);
    expect(await css()).toMatch(/\.calc-field input, \.calc-field select \{[^}]*font-size: 1rem/);
  });
});
