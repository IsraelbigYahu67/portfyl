import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import Watchlists from "./Watchlists";

const api = vi.hoisted(() => ({
  fetchWatchlists: vi.fn(),
  fetchAlerts: vi.fn(),
  fetchDiscordWebhook: vi.fn(),
  fetchCapabilities: vi.fn(),
  createAlert: vi.fn(),
  updateAlert: vi.fn(),
  deleteAlert: vi.fn(),
  checkAlerts: vi.fn(),
  createWatchlist: vi.fn(),
}));
const portfolioState = vi.hoisted(() => ({ isCombined: true }));

vi.mock("../api", () => api);
vi.mock("../components/ui/Toast", () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn() }) }));
vi.mock("../hooks/useStockIntentPrefetch", () => ({ useStockIntentPrefetch: () => ({}) }));
vi.mock("../App", () => ({
  usePortfolio: () => ({
    isCombined: portfolioState.isCombined,
    activePortfolios: [{ id: "p-1", name: "Main" }, { id: "p-2", name: "Side" }],
    setCurrentId: vi.fn(),
  }),
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter><Watchlists /></MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  portfolioState.isCombined = true;
  api.fetchWatchlists.mockResolvedValue([]);
  api.fetchAlerts.mockResolvedValue([]);
  api.fetchDiscordWebhook.mockResolvedValue({ connected: true });
  api.fetchCapabilities.mockResolvedValue({ capabilities: ["notification_integrations"] });
});

it("price alerts show the notice and are not fetched when combined", async () => {
  renderPage();
  expect(await screen.findByText("This page works with one portfolio.")).toBeInTheDocument();
  // The notice names the section it replaces.
  expect(screen.getByRole("status", { name: "Price Alerts" })).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Price Alerts" })).not.toBeInTheDocument();
  expect(api.fetchAlerts).not.toHaveBeenCalled();
  expect(api.fetchDiscordWebhook).not.toHaveBeenCalled();
});

it("price alerts load for a single portfolio", async () => {
  portfolioState.isCombined = false;
  renderPage();
  expect(await screen.findByRole("region", { name: "Price Alerts" })).toBeInTheDocument();
  expect(api.fetchAlerts).toHaveBeenCalled();
});
