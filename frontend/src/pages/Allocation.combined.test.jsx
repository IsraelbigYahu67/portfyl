import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import Allocation from "./Allocation";

const api = vi.hoisted(() => ({
  fetchAllHoldings: vi.fn(),
  fetchSectorBreakdown: vi.fn(),
}));
const portfolioState = vi.hoisted(() => ({ isCombined: false }));

vi.mock("../api", () => api);
vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD", rate: 22 }),
  usePortfolio: () => ({
    current: portfolioState.isCombined ? null : { id: "portfolio-1" },
    isCombined: portfolioState.isCombined,
  }),
}));
vi.mock("../hooks/useT212Sync", () => ({ useT212Sync: () => ({ connected: false, positionsQuery: {} }) }));
vi.mock("../components/StockDetail", () => ({
  TickerLink: ({ ticker, children }) => <span>{children || ticker}</span>,
  useStockDetail: () => ({ openStock: vi.fn() }),
}));
vi.mock("../components/BreakdownChart", () => ({ default: ({ title }) => <div>{title}</div> }));
vi.mock("../components/AllocationTargets", () => ({
  default: () => <section aria-label="Target allocation">targets</section>,
}));

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <Allocation />
    </QueryClientProvider>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  portfolioState.isCombined = false;
  api.fetchAllHoldings.mockResolvedValue([
    { ticker: "AAPL", name: "Apple", shares: 10, avg_cost: 100, current_price: 100, currency: "USD", market_value: 1000, weight: 100, closed: false, pnl: 10, pnl_percent: 1, dividends: 0 },
  ]);
  api.fetchSectorBreakdown.mockResolvedValue({ sectors: [], asset_types: [], currencies: [], countries: [] });
});

it("shows the allocation targets for a single portfolio", async () => {
  renderPage();
  expect(await screen.findByRole("region", { name: "Target allocation" })).toBeInTheDocument();
});

it("allocation hides targets when combined", async () => {
  portfolioState.isCombined = true;
  renderPage();
  await screen.findAllByText("AAPL");
  expect(screen.queryByRole("region", { name: "Target allocation" })).not.toBeInTheDocument();
});
