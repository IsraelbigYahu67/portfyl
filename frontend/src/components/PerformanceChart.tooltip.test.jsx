import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { CustomTooltip } from "./PerformanceChart";
import { I18nProvider } from "../i18n/I18nProvider";
import { setFormatLanguage } from "../lib/format";

afterEach(() => setFormatLanguage("en"));

const row = {
  date: "2025-03-01",
  value: 1100,
  invested: 900,
  pnl: 200,
  pnl_pct: 12.5,
  pnl_mwrr: 9.75,
  total_pnl: 999,
  total_pnl_pct: 77,
  bench_sp500: 4.2,
};

const benchmarkMeta = [{ key: "sp500", label: "S&P 500", color: "red" }];

function renderTooltip(overrides = {}, props = {}) {
  return render(
    <I18nProvider initial="en">
      <CustomTooltip
        active
        label="2025-03-01"
        payload={[{ payload: { ...row, ...overrides } }]}
        currency="USD"
        benchmarkMeta={benchmarkMeta}
        {...props}
      />
    </I18nProvider>,
  );
}

const valueOf = (label) => screen.getByText(label).nextElementSibling;

describe("PerformanceChart tooltip", () => {
  it("shows the date, then P&L, MWRR and TWRR for the period", () => {
    renderTooltip();
    expect(screen.getByText("2025-03-01")).toBeInTheDocument();
    expect(valueOf("P&L")).toHaveTextContent("$200.00");
    expect(valueOf("P&L")).toHaveClass("text-gain");
    expect(valueOf("MWRR")).toHaveTextContent("+9.75%");
    expect(valueOf("MWRR")).toHaveClass("text-gain");
    expect(valueOf("TWRR")).toHaveTextContent("+12.50%");
    expect(valueOf("TWRR")).toHaveClass("text-gain");
  });

  it("colours a loss as a loss", () => {
    renderTooltip({ pnl: -50, pnl_mwrr: -1.5, pnl_pct: -2 });
    expect(valueOf("P&L")).toHaveClass("text-loss");
    expect(valueOf("MWRR")).toHaveClass("text-loss");
    expect(valueOf("TWRR")).toHaveClass("text-loss");
  });

  it("shows a dash when MWRR is missing", () => {
    renderTooltip({ pnl_mwrr: null });
    expect(valueOf("MWRR")).toHaveTextContent("\u2014");
    expect(valueOf("MWRR")).toHaveClass("text-muted");
    renderTooltip({ pnl_mwrr: undefined });
    expect(screen.getAllByText("\u2014")).toHaveLength(2);
  });

  it("does not show Value, Deposited or the total rows", () => {
    renderTooltip();
    for (const name of ["Value", "Deposited", "Total P&L", "Period P&L", "Total % (TWR)", "Period % (TWR)"]) {
      expect(screen.queryByText(name)).not.toBeInTheDocument();
    }
    expect(screen.queryByText("$1,100.00")).not.toBeInTheDocument();
  });

  it("keeps the benchmark rows and explains both acronyms once", () => {
    renderTooltip();
    expect(screen.getByText("S&P 500")).toBeInTheDocument();
    expect(screen.getByText("+4.20%")).toBeInTheDocument();
    expect(screen.getByText(/MWRR = money-weighted return.*TWRR = time-weighted return/)).toBeInTheDocument();
  });

  it("renders nothing when inactive", () => {
    const { container } = renderTooltip({}, { active: false });
    expect(container).toBeEmptyDOMElement();
  });
});
