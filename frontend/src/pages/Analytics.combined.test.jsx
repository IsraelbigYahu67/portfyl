import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";

import Analytics from "./Analytics";

const api = vi.hoisted(() => ({
  fetchRiskMetrics: vi.fn(),
  fetchSectorBreakdown: vi.fn(),
  fetchBenchmarkCatalog: vi.fn(),
  fetchBenchmarkComparison: vi.fn(),
}));

vi.mock("../api", () => api);
vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD", rate: 22 }),
  usePortfolio: () => ({ current: null, isCombined: true, activePortfolios: [] }),
}));
vi.mock("../components/StockDetail", () => ({
  TickerLink: ({ ticker, children }) => <span>{children || ticker}</span>,
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Analytics />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.fetchBenchmarkCatalog.mockResolvedValue([
    { id: "b1", name: "S&P 500", ticker: "^GSPC", is_preset: true, is_default: false },
    { id: "b2", name: "My basket", is_preset: false, is_default: true },
  ]);
  api.fetchRiskMetrics.mockResolvedValue({
    sharpe_ratio: 1.2,
    sortino_ratio: 1.4,
    total_return: 8,
    annualized_return: 8,
    annualized_volatility: 10,
    win_rate: 55,
    positive_days: 11,
    negative_days: 9,
    max_drawdown: -5,
    current_drawdown: -1,
    best_day: 2,
    worst_day: -2,
  });
  api.fetchBenchmarkComparison.mockResolvedValue({ series: [] });
});

it("analytics hides benchmark editing when combined", async () => {
  renderPage();

  // The analytics themselves are served for the combined scope, not replaced by a notice.
  // (The default benchmark is auto-selected once the catalog lands, which re-runs the queries.)
  await waitFor(() => expect(api.fetchRiskMetrics).toHaveBeenCalledWith("1y", "b2"));
  await waitFor(() => expect(screen.getByText("Sharpe Ratio")).toBeInTheDocument());
  expect(screen.queryByText("This page works with one portfolio.")).not.toBeInTheDocument();

  // Picking a benchmark stays possible, but there is no way to create, edit or set a default.
  expect(screen.getByRole("combobox", { name: /benchmark for beta/i })).toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: /(add|create|new|edit|delete|set as default|make default)/i }),
  ).not.toBeInTheDocument();
});
