import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import Dashboard from "./Dashboard";

const api = vi.hoisted(() => ({
  fetchSummary: vi.fn(),
  fetchHoldings: vi.fn(),
  fetchPerformance: vi.fn(),
  fetchBenchmarks: vi.fn(),
  fetchMovers: vi.fn(),
  fetchEarnings: vi.fn(),
  fetchInsiderBuys: vi.fn(),
  fetchDividends: vi.fn(),
  fetchCapabilities: vi.fn(),
  fetchRiskMetrics: vi.fn(),
  fetchSectorBreakdown: vi.fn(),
  fetchDividendForecast: vi.fn(),
  fetchHeatmap: vi.fn(),
}));
const edition = vi.hoisted(() => ({
  fetchEditionDashboardSignals: vi.fn(),
  fetchEditionPlanCapabilities: vi.fn(),
}));
const portfolioState = vi.hoisted(() => ({ isCombined: false }));

vi.mock("../api", () => api);
vi.mock("../analytics/useRegisteredActivation", () => ({
  useRegisteredActivation: () => ({ recordPopulatedDashboard: vi.fn(() => true) }),
}));
vi.mock("@edition-manifest", () => edition);
vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD", rate: 22 }),
  usePortfolio: () => ({
    current: portfolioState.isCombined ? null : { id: "portfolio-1", brokers: ["xtb"] },
    isCombined: portfolioState.isCombined,
    portfolios: [],
  }),
}));
vi.mock("../auth/AuthProvider", () => ({ useAuth: () => ({ currentWorkspace: { id: "workspace-1" } }) }));
vi.mock("../hooks/useT212Sync", () => ({ useT212Sync: () => ({ connected: false, positionsQuery: {} }) }));
vi.mock("../components/DashboardGrid", () => ({
  default: ({ children }) => (
    <div>
      {["attention", "performance", "composition", "concentration", "movers", "dividends"]
        .filter((key) => children[key])
        .map((key) => <section key={key}>{children[key]}</section>)}
    </div>
  ),
}));
vi.mock("../components/PortfolioHero", () => ({ default: () => <div>Healthy portfolio hero</div> }));
vi.mock("../components/PerformanceChart", () => ({ default: () => <div>Healthy performance chart</div> }));
vi.mock("../components/Heatmap", () => ({ default: () => <div>Healthy heatmap</div> }));
vi.mock("../components/TickerLink", () => ({
  TickerLink: ({ ticker, children }) => <span>{children || ticker}</span>,
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <Dashboard />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
  portfolioState.isCombined = false;
  api.fetchSummary.mockResolvedValue({ total_value: 1000, total_pnl: 100 });
  api.fetchHoldings.mockResolvedValue([{ ticker: "MSFT", weight: 100, market_value: 1000 }]);
  api.fetchPerformance.mockResolvedValue([{ date: "2026-09-01", value: 1000 }]);
  api.fetchBenchmarks.mockResolvedValue({});
  api.fetchMovers.mockResolvedValue({ gainers: [], losers: [] });
  api.fetchEarnings.mockResolvedValue([]);
  api.fetchHeatmap.mockResolvedValue([]);
  api.fetchInsiderBuys.mockResolvedValue([]);
  api.fetchDividends.mockResolvedValue([]);
  api.fetchCapabilities.mockResolvedValue({ capabilities: [] });
  edition.fetchEditionPlanCapabilities.mockResolvedValue(null);
  edition.fetchEditionDashboardSignals.mockResolvedValue({
    taxReport: { summary: { fx_complete: false } },
  });
});

it("shows the tax signal for a single portfolio", async () => {
  renderPage();
  expect(await screen.findByText("Tax data incomplete")).toBeInTheDocument();
});

it("dashboard hides tax card when combined", async () => {
  portfolioState.isCombined = true;
  renderPage();
  expect(await screen.findByText("Healthy portfolio hero")).toBeInTheDocument();
  await waitFor(() => expect(api.fetchHoldings).toHaveBeenCalled());
  expect(screen.queryByText("Tax data incomplete")).not.toBeInTheDocument();
  // The tax signal is not even requested: it reads a single portfolio.
  expect(edition.fetchEditionDashboardSignals).not.toHaveBeenCalled();
});
