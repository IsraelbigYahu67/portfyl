import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import PerformanceChart from "./PerformanceChart";
import CashBalanceChart from "./CashBalanceChart";
import AllocationChart from "./AllocationChart";
import BreakdownChart from "./BreakdownChart";
import CompositionCard from "./dashboard/CompositionCard";
import { I18nProvider } from "../i18n/I18nProvider";
import { setFormatLanguage } from "../lib/format";

// Audit 166: every chart has a text alternative, either a sentence on the chart
// (role="img") or, where a text list sits beside it, a picture hidden from
// assistive technology.
afterEach(() => setFormatLanguage("en"));

const perf = [
  { date: "2025-01-01", value: 1000, invested: 900, pnl_pct: 0 },
  { date: "2025-02-01", value: 1200, invested: 900, pnl_pct: 20 },
  { date: "2025-03-01", value: 1100, invested: 900, pnl_pct: 10 },
];

describe("PerformanceChart", () => {
  it("describes the value series in a sentence", () => {
    render(<PerformanceChart data={perf} currency="USD" mode="value" />);
    expect(screen.getByRole("img")).toHaveAccessibleName(
      "Portfolio value from January 1, 2025 to March 1, 2025: $1,000.00 at the start, $1,100.00 at the end, lowest $1,000.00, highest $1,200.00.",
    );
  });

  it("describes the time-weighted return and names the benchmarks", () => {
    render(
      <PerformanceChart
        data={perf}
        mode="growth"
        benchmarks={{ sp500: [{ date: "2025-01-01", pct: 0 }, { date: "2025-03-01", pct: 5 }] }}
        benchmarkMeta={[{ key: "sp500", label: "S&P 500", color: "red" }]}
      />,
    );
    const label = screen.getByRole("img").getAttribute("aria-label");
    expect(label).toContain("Time-weighted return from January 1, 2025 to March 1, 2025: +0.00% at the start, +10.00% at the end, lowest +0.00%, highest +20.00%.");
    expect(label).toContain("Compared with S&P 500.");
  });

  it("speaks the app language", async () => {
    render(<I18nProvider initial="cs"><PerformanceChart data={perf} mode="value" currency="CZK" /></I18nProvider>);
    const label = (await screen.findByRole("img")).getAttribute("aria-label");
    expect(label).toMatch(/^Hodnota portfolia od 1\. ledna 2025 do 1\. března 2025: na začátku/);
  });
});

describe("CashBalanceChart", () => {
  it("describes the balance", () => {
    render(<CashBalanceChart currency="EUR" data={[{ date: "2025-01-01", balance: 50 }, { date: "2025-02-01", balance: 80 }]} />);
    expect(screen.getByRole("img")).toHaveAccessibleName(
      "Cash balance from January 1, 2025 to February 1, 2025: €50.00 at the start, €80.00 at the end, lowest €50.00, highest €80.00.",
    );
  });
});

describe("AllocationChart", () => {
  it("lists the largest holdings with their share", () => {
    const holdings = [
      { ticker: "AAPL", market_value: 500, weight: 50 },
      { ticker: "MSFT", market_value: 300, weight: 30 },
      { ticker: "VWCE", market_value: 200, weight: 20 },
    ];
    render(<AllocationChart holdings={holdings} currency="USD" />);
    expect(screen.getByRole("img")).toHaveAccessibleName("Allocation by holding: AAPL 50.0%, MSFT 30.0%, VWCE 20.0%.");
  });

  it("says so when there is nothing to show", () => {
    render(<AllocationChart holdings={[]} />);
    expect(screen.getByText("No holdings yet.")).toBeInTheDocument();
  });
});

describe("donuts that have a legend beside them", () => {
  it("hides the BreakdownChart donut from assistive technology but keeps the legend", () => {
    const { container } = render(
      <BreakdownChart title="By sector" currencyLabel="USD" data={[{ name: "Tech", weight: 60 }, { name: "Energy", weight: 40 }]} />,
    );
    expect(container.querySelector(".pie-pop")).toHaveAttribute("aria-hidden", "true");
    expect(screen.getByText("Tech")).toBeInTheDocument();
  });

  it("hides the CompositionCard donut and keeps the composition list", () => {
    const breakdown = { sectors: [{ name: "Tech", weight: 60, value: 600 }, { name: "Energy", weight: 40, value: 400 }] };
    const { container } = render(<MemoryRouter><CompositionCard breakdown={breakdown} currency="USD" /></MemoryRouter>);
    expect(container.querySelector(".pie-pop")).toHaveAttribute("aria-hidden", "true");
    expect(screen.getAllByText("Tech").length).toBeGreaterThan(0);
  });
});
