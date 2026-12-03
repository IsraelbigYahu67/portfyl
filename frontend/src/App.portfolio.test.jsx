import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App, { usePortfolio } from "./App";
import { COMBINED_PORTFOLIO_ID, applyRequestInterceptors, getActivePortfolioId } from "./api";
import { resetRouteFocusAnnouncerForTests } from "./hooks/useRouteFocusAnnouncer";
import { TRACKER_HOME } from "./lib/routes";

const ID_1 = "11111111-1111-4111-8111-111111111111";
const ID_2 = "22222222-2222-4222-8222-222222222222";
const mocks = vi.hoisted(() => ({ fetchCapabilities: vi.fn(), fetchPortfolios: vi.fn() }));

vi.mock("./auth/AuthProvider", () => ({
  AuthProvider: ({ children }) => children,
  useAuth: () => ({
    ready: true,
    user: { email: "tester@portfyl.com" },
    currentWorkspace: { id: "workspace-1" },
    loginWithIdToken: vi.fn(),
    logout: vi.fn(),
    logoutAll: vi.fn(),
  }),
}));

vi.mock("./api", async () => {
  const actual = await vi.importActual("./api");
  return {
    ...actual,
    fetchCapabilities: mocks.fetchCapabilities,
    fetchBillingStatus: () => Promise.resolve({ plan: "free", source: "free", trial_ended_reason: null }),
    fetchFxRate: () => Promise.resolve({ rate: 20 }),
    fetchPortfolios: mocks.fetchPortfolios,
  };
});

// Replaces the prefetcher with a probe of the portfolio context.
vi.mock("./components/StartupPrefetch", () => ({
  default: () => {
    const { currentId, current, isCombined, ready } = usePortfolio();
    return (
      <>
        <output data-testid="current-id">{currentId ?? "none"}</output>
        <output data-testid="is-combined">{String(isCombined)}</output>
        <output data-testid="current-null">{String(current === null)}</output>
        <output data-testid="ready">{String(ready)}</output>
      </>
    );
  },
}));
vi.mock("./pages/Dashboard", () => ({ default: () => <h1>Portfolio overview</h1> }));
vi.mock("./pages/Import", () => ({ default: () => <h1>Portfolio import</h1> }));
vi.mock("./pages/Cash", () => ({ default: () => <div>Cash page</div> }));

function renderApp() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[TRACKER_HOME]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const TWO_ACTIVE = [
  { id: ID_1, name: "Trading 212", is_default: true, transaction_count: 4, activation_state: "active" },
  { id: ID_2, name: "IBKR", is_default: false, transaction_count: 2, activation_state: "active" },
];

describe("PortfolioProvider with the All portfolios sentinel", () => {
  beforeEach(() => {
    resetRouteFocusAnnouncerForTests();
    localStorage.clear();
    localStorage.setItem("sb_theme", "light");
    mocks.fetchCapabilities.mockReset().mockResolvedValue({ capabilities: [] });
    mocks.fetchPortfolios.mockReset().mockResolvedValue(TWO_ACTIVE);
  });

  it("keeps all when two active portfolios", async () => {
    localStorage.setItem("sb_portfolio_id", COMBINED_PORTFOLIO_ID);
    renderApp();

    await screen.findByRole("heading", { name: /portfolio overview/i });
    await waitFor(() => expect(mocks.fetchPortfolios).toHaveBeenCalled());
    expect(screen.getByTestId("current-id")).toHaveTextContent("all");
    expect(screen.getByTestId("is-combined")).toHaveTextContent("true");
    expect(screen.getByTestId("current-null")).toHaveTextContent("true");
    expect(screen.getByTestId("ready")).toHaveTextContent("true");
    expect(localStorage.getItem("sb_portfolio_id")).toBe("all");

    const config = applyRequestInterceptors({ method: "get", url: "/portfolio/summary", headers: {} });
    expect(config.params.portfolio_id).toBe("all");
  });

  it("falls back from all when fewer than two active portfolios", async () => {
    localStorage.setItem("sb_portfolio_id", COMBINED_PORTFOLIO_ID);
    mocks.fetchPortfolios.mockResolvedValue([
      TWO_ACTIVE[0],
      { ...TWO_ACTIVE[1], activation_state: "pending_import" },
    ]);
    renderApp();

    await waitFor(() => expect(screen.getByTestId("current-id")).toHaveTextContent(ID_1));
    expect(screen.getByTestId("is-combined")).toHaveTextContent("false");
    expect(getActivePortfolioId()).toBe(ID_1);
    expect(localStorage.getItem("sb_portfolio_id")).toBe(ID_1);
    const config = applyRequestInterceptors({ method: "get", url: "/portfolio/summary", headers: {} });
    expect(config.params.portfolio_id).toBe(ID_1);
  });

  it("selecting All portfolios in the switcher stores all", async () => {
    localStorage.setItem("sb_portfolio_id", ID_1);
    renderApp();

    await screen.findByRole("heading", { name: /portfolio overview/i });
    expect(screen.getByTestId("is-combined")).toHaveTextContent("false");
    fireEvent.click(screen.getAllByRole("button", { name: /switch portfolio/i })[0]);
    fireEvent.click(screen.getByRole("button", { name: "All portfolios" }));

    await waitFor(() => expect(screen.getByTestId("is-combined")).toHaveTextContent("true"));
    expect(getActivePortfolioId()).toBe("all");
    expect(localStorage.getItem("sb_portfolio_id")).toBe("all");
  });

  it("drops a stored id that is neither all nor a UUID", async () => {
    localStorage.setItem("sb_portfolio_id", "42");
    mocks.fetchPortfolios.mockResolvedValue([TWO_ACTIVE[0]]);
    renderApp();

    await waitFor(() => expect(screen.getByTestId("current-id")).toHaveTextContent(ID_1));
    expect(screen.getByTestId("is-combined")).toHaveTextContent("false");
  });
});
