import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";

import Dividends from "./Dividends";

const api = vi.hoisted(() => ({
  fetchDividends: vi.fn(),
  fetchDividendForecast: vi.fn(),
  fetchDividendGrowth: vi.fn(),
}));

vi.mock("../api", () => api);
vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD", rate: 1 }),
  usePortfolio: () => ({ current: null, isCombined: true, activePortfolios: [] }),
}));
vi.mock("../components/StockDetail", () => ({
  useStockDetail: () => ({ openStock: vi.fn() }),
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Dividends />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.fetchDividends.mockResolvedValue([
    {
      ticker: "MSFT", name: "Microsoft", shares: 40, currency: "USD", dividend_rate: 3.32,
      dividend_yield: 0.72, annual_income: 132.8, ex_date: "2099-08-20", pay_date: "2099-09-10",
      date_status: "complete", income_status: "estimated", warnings: [], source: "yahoo_finance",
      as_of: "2026-09-13T10:30:00Z",
    },
  ]);
  api.fetchDividendForecast.mockResolvedValue({ months: [], year: 2026, total_paid: 0, total_estimated: 0 });
  api.fetchDividendGrowth.mockResolvedValue([]);
});

it("dividends are combined, not replaced by the one-portfolio notice", async () => {
  renderPage();
  expect(await screen.findByRole("heading", { name: /known upcoming dates/i })).toBeInTheDocument();
  expect(screen.getByText("MSFT")).toBeInTheDocument();
  expect(screen.queryByText("This page works with one portfolio.")).not.toBeInTheDocument();
  expect(api.fetchDividends).toHaveBeenCalledTimes(1);
});
