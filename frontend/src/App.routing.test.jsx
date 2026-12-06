import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App, { usePortfolio } from "./App";
import AnalyticsProvider from "./analytics/AnalyticsProvider";
import { createMemoryAdapter } from "./analytics/analyticsClient";
import { resetRouteFocusAnnouncerForTests } from "./hooks/useRouteFocusAnnouncer";
import { TRACKER_HOME } from "./lib/routes";

const PORTFOLIO_ID = "11111111-1111-4111-8111-111111111111";
const mocks = vi.hoisted(() => ({
  fetchCapabilities: vi.fn(),
  fetchPortfolios: vi.fn(),
  // Flipped by the signed-out describe below; everything else is signed in.
  signedIn: true,
}));

vi.mock("./auth/AuthProvider", () => ({
  AuthProvider: ({ children }) => children,
  useAuth: () => ({
    ready: true,
    user: mocks.signedIn ? { email: "tester@portfyl.com" } : null,
    currentWorkspace: mocks.signedIn ? { id: "workspace-1" } : null,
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
    // The cloud shell's trial banner reads the billing status.
    fetchBillingStatus: () => Promise.resolve({ plan: "free", source: "free", trial_ended_reason: null }),
    fetchFxRate: () => Promise.resolve({ rate: 20 }),
    fetchPortfolios: mocks.fetchPortfolios,
  };
});

vi.mock("./components/StartupPrefetch", () => ({ default: () => {
  const { currentId, ready } = usePortfolio();
  return <output data-testid="portfolio-ready">{ready ? currentId : "not ready"}</output>;
} }));
vi.mock("./pages/Dashboard", () => ({
  default: () => <h1>Portfolio overview</h1>,
}));
vi.mock("./pages/Onboarding", () => ({
  default: () => (
    <>
      <h1>Create your first portfolio</h1>
      <button type="button">Explore sample portfolio</button>
    </>
  ),
}));
vi.mock("./pages/Import", () => ({
  default: ({ focused = false }) => <h1>{focused ? "Focused pending import" : "Portfolio import"}</h1>,
}));
vi.mock("./pages/Cash", () => ({ default: () => <div>Cash page</div> }));

function LocationProbe() {
  const { pathname, search } = useLocation();
  return (
    <>
      <output data-testid="location">{pathname}</output>
      <output data-testid="search">{search}</output>
    </>
  );
}

function renderApp(path = TRACKER_HOME) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  const app = (
    <MemoryRouter initialEntries={[path]}>
      <LocationProbe />
      <App />
    </MemoryRouter>
  );
  const view = render(
    <QueryClientProvider client={queryClient}>
      {/* The sign-in pages report analytics events; the real provider sits above App. */}
      {mocks.signedIn
        ? app
        : <AnalyticsProvider initialConsent="pending" adapterFactory={() => createMemoryAdapter()}>{app}</AnalyticsProvider>}
    </QueryClientProvider>,
  );
  return { ...view, queryClient };
}

// Every path a failed portfolio load must cover; Set drops TRACKER_HOME's
// duplicate in the cloud edition, where it is "/dashboard".
const LOAD_FAILURE_PATHS = [...new Set([TRACKER_HOME, "/dashboard", "/onboarding/preview", "/import"])];

describe("authenticated routing", () => {
  beforeEach(() => {
    resetRouteFocusAnnouncerForTests();
    localStorage.clear();
    localStorage.setItem("sb_portfolio_id", PORTFOLIO_ID);
    localStorage.setItem("sb_theme", "light");
    mocks.fetchCapabilities.mockReset().mockResolvedValue({ capabilities: [] });
    mocks.fetchPortfolios.mockReset().mockResolvedValue([{
      id: PORTFOLIO_ID,
      name: "CSV portfolio",
      is_default: true,
      transaction_count: 0,
    }]);
  });

  it("routes a portfolio user directly to Dashboard without broker state", async () => {
    localStorage.removeItem("sb_platform");
    renderApp();

    expect(await screen.findByRole("heading", { name: /portfolio overview/i }))
      .toBeInTheDocument();
  });

  it("removes the obsolete platform key", async () => {
    localStorage.setItem("sb_platform", "t212");
    renderApp();

    await screen.findByRole("heading", { name: /portfolio overview/i });
    expect(localStorage.getItem("sb_platform")).toBeNull();
  });

  it("keeps users with no portfolio in onboarding", async () => {
    mocks.fetchPortfolios.mockResolvedValue([]);
    renderApp();

    expect(await screen.findByRole("heading", { name: /create your first portfolio/i }))
      .toBeInTheDocument();
  });

  it("lets a portfolio user replay onboarding as a full-screen preview", async () => {
    renderApp("/onboarding/preview");

    expect(await screen.findByText(/onboarding preview/i)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /which broker do you use/i })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /portfolio overview/i })).not.toBeInTheDocument();
  });

  it("serves the preview, not the real onboarding, to a user without a portfolio", async () => {
    mocks.fetchPortfolios.mockResolvedValue([]);
    renderApp("/onboarding/preview");

    expect(await screen.findByText(/onboarding preview/i)).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /create your first portfolio/i }))
      .not.toBeInTheDocument();
  });

  it("serves the preview on its trailing-slash URL", async () => {
    renderApp("/onboarding/preview/");

    expect(await screen.findByText(/onboarding preview/i)).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /portfolio overview/i })).not.toBeInTheDocument();
  });

  it.each(LOAD_FAILURE_PATHS)("shows a retry state instead of onboarding when portfolios fail to load on %s", async (path) => {
    mocks.fetchPortfolios.mockRejectedValue(new Error("Request failed with status code 503"));
    renderApp(path);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/couldn't load your portfolios/i);
    expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /create your first portfolio/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /explore sample portfolio/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/onboarding preview/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /portfolio overview/i })).not.toBeInTheDocument();
  });

  it("loads the app with the stored portfolio ready once Retry succeeds", async () => {
    mocks.fetchPortfolios.mockRejectedValueOnce(new Error("Request failed with status code 503"));
    renderApp();

    fireEvent.click(await screen.findByRole("button", { name: /retry/i }));

    expect(await screen.findByRole("heading", { name: /portfolio overview/i })).toBeInTheDocument();
    expect(mocks.fetchPortfolios).toHaveBeenCalledTimes(2);
    expect(screen.getByTestId("portfolio-ready")).toHaveTextContent(PORTFOLIO_ID);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("keeps the loaded portfolios when only a background refresh fails", async () => {
    const secondId = "33333333-3333-4333-8333-333333333333";
    mocks.fetchPortfolios
      .mockResolvedValueOnce([
        { id: PORTFOLIO_ID, name: "First portfolio", is_default: true, transaction_count: 1 },
        { id: secondId, name: "Second portfolio", is_default: false, transaction_count: 0 },
      ])
      .mockRejectedValue(new Error("Request failed with status code 503"));
    const { queryClient } = renderApp();
    await screen.findByRole("heading", { name: /portfolio overview/i });

    // Switching portfolios refetches the list; that refetch fails.
    fireEvent.click(screen.getAllByRole("button", { name: /switch portfolio/i })[0]);
    fireEvent.click(screen.getByText("Second portfolio").closest("button"));
    await waitFor(() => expect(queryClient.getQueryState(["portfolios"])?.status).toBe("error"));

    expect(screen.getByRole("heading", { name: /portfolio overview/i })).toBeInTheDocument();
    expect(screen.queryByText(/couldn't load your portfolios/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /create your first portfolio/i })).not.toBeInTheDocument();
  });

  it("restores a pending onboarding import without mounting portfolio navigation", async () => {
    mocks.fetchPortfolios.mockResolvedValue([{
      id: PORTFOLIO_ID,
      name: "My portfolio",
      is_default: true,
      transaction_count: 0,
      activation_state: "pending_import",
    }]);
    renderApp("/import");

    expect(await screen.findByRole("heading", { name: "Focused pending import" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /dashboard/i })).not.toBeInTheDocument();
  });

  it("keeps a pending record hidden from the normal portfolio switcher", async () => {
    mocks.fetchPortfolios.mockResolvedValue([
      { id: PORTFOLIO_ID, name: "Active portfolio", is_default: true, transaction_count: 1, activation_state: "active" },
      { id: "33333333-3333-4333-8333-333333333333", name: "Pending import", is_default: false, transaction_count: 0, activation_state: "pending_import" },
    ]);
    renderApp();
    await screen.findByRole("heading", { name: /portfolio overview/i });
    fireEvent.click(screen.getAllByRole("button", { name: /switch portfolio/i })[0]);
    expect(screen.getAllByText("Active portfolio").length).toBeGreaterThan(0);
    expect(screen.queryByText("Pending import")).not.toBeInTheDocument();
  });

  it("keeps edition navigation capability-filtered", async () => {
    const editionLink = import.meta.env.VITE_PORTFYL_EDITION === "cloud"
      ? { capability: "settings", name: /plans/i }
      : { capability: "tax_report", name: /tax report/i };
    const first = renderApp();
    await screen.findByRole("heading", { name: /portfolio overview/i });
    expect(screen.queryByRole("link", { name: editionLink.name })).not.toBeInTheDocument();
    first.unmount();

    mocks.fetchCapabilities.mockResolvedValue({ capabilities: [editionLink.capability] });
    renderApp();
    expect(await screen.findByRole("link", { name: editionLink.name })).toBeInTheDocument();
  });

  it("shows portfolio navigation without a platform reset action", async () => {
    renderApp();

    await screen.findByRole("heading", { name: /portfolio overview/i });
    expect(screen.getAllByRole("link", { name: /dashboard/i }).length).toBeGreaterThan(0);
    expect(screen.queryByRole("button", { name: /trading 212|change platform/i }))
      .not.toBeInTheDocument();
  });

  it("switches portfolios without writing obsolete platform state", async () => {
    mocks.fetchPortfolios.mockResolvedValue([
      {
        id: PORTFOLIO_ID,
        name: "CSV portfolio",
        is_default: true,
        transaction_count: 0,
      },
      {
        id: "33333333-3333-4333-8333-333333333333",
        name: "Second portfolio",
        is_default: false,
        transaction_count: 2,
      },
    ]);
    renderApp();
    await screen.findByRole("heading", { name: /portfolio overview/i });
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    const removeItem = vi.spyOn(Storage.prototype, "removeItem");

    fireEvent.click(screen.getAllByRole("button", { name: /switch portfolio/i })[0]);
    fireEvent.click(screen.getByText("Second portfolio").closest("button"));

    expect(setItem.mock.calls.some(([key]) => key === "sb_platform")).toBe(false);
    expect(removeItem.mock.calls.some(([key]) => key === "sb_platform")).toBe(false);
  });

  it("routes to Cash and exposes it in navigation", async () => {
    renderApp("/cash");

    expect(await screen.findByText("Cash page")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Cash" })).toBeInTheDocument();
  });

  it("keeps the switched portfolio ready while refreshing workspace metadata", async () => {
    const secondId = "33333333-3333-4333-8333-333333333333";
    const portfolios = [
      { id: PORTFOLIO_ID, name: "First portfolio", is_default: true, transaction_count: 1 },
      { id: secondId, name: "Second portfolio", is_default: false, transaction_count: 0 },
    ];
    let resolveRefresh;
    mocks.fetchPortfolios.mockResolvedValueOnce(portfolios).mockImplementation(
      () => new Promise(resolve => { resolveRefresh = resolve; }),
    );
    renderApp();
    await screen.findByRole("heading", { name: /portfolio overview/i });
    fireEvent.click(screen.getAllByRole("button", { name: /switch portfolio/i })[0]);
    fireEvent.click(screen.getByText("Second portfolio").closest("button"));
    await waitFor(() => expect(mocks.fetchPortfolios).toHaveBeenCalledTimes(2));
    expect(screen.getByTestId("portfolio-ready")).toHaveTextContent(secondId);
    resolveRefresh(portfolios);
    await waitFor(() => expect(screen.getByTestId("portfolio-ready")).toHaveTextContent(secondId));
  });

  it("shows the 404 screen inside the shell for an address that is no page", async () => {
    renderApp("/no-such-page");

    expect(await screen.findByRole("heading", { name: /this page doesn't exist/i })).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent("/no-such-page");
    // Inside the shell: the sidebar navigation is still there.
    expect(screen.getAllByRole("link", { name: /dashboard/i }).length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: /go to dashboard/i }));
    expect(await screen.findByRole("heading", { name: /portfolio overview/i })).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent(new RegExp(`^${TRACKER_HOME}$`));
  });

  it("still sends a signed-in visitor on a sign-in URL home instead of showing a 404", async () => {
    renderApp("/login");

    expect(await screen.findByRole("heading", { name: /portfolio overview/i })).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent(new RegExp(`^${TRACKER_HOME}$`));
  });

  it("redirects the retired overview route to the tracker home", async () => {
    renderApp("/overview");

    await waitFor(() => {
      expect(screen.getByTestId("location").textContent).toBe(TRACKER_HOME);
    });
    expect(await screen.findByRole("heading", { name: /portfolio overview/i }))
      .toBeInTheDocument();
  });
});

describe("signed-out routing", () => {
  beforeEach(() => {
    resetRouteFocusAnnouncerForTests();
    localStorage.clear();
    localStorage.setItem("sb_theme", "light");
    mocks.signedIn = false;
  });
  afterEach(() => {
    mocks.signedIn = true;
  });

  // After logging out the page used to show the login form while the address
  // bar still said /settings (or whatever page the person was on).
  it.each(["/settings", "/allocation", "/onboarding?broker=xtb", "/"])(
    "moves %s to /login instead of showing the login form under the old address",
    async (path) => {
      renderApp(path);

      await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/login$/));
    },
  );

  it("remembers the page in ?next= so the login brings the visitor back to it", async () => {
    renderApp("/settings?section=security");

    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/login$/));
    expect(screen.getByTestId("search")).toHaveTextContent("?next=%2Fsettings%3Fsection%3Dsecurity");
  });

  it.each(["/no-such-page", "/settings/extra"])("shows a full-screen 404 for %s instead of the login form", async (path) => {
    renderApp(path);

    expect(await screen.findByRole("heading", { name: /this page doesn't exist/i })).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent(path);
    fireEvent.click(screen.getByRole("button", { name: /^sign in$/i }));
    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/login$/));
  });

  it("keeps the query of the e-mail verified notice", async () => {
    renderApp("/login?verified=1");

    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent(/^\/login$/));
    expect(screen.getByTestId("search")).toHaveTextContent("?verified=1");
  });

  it.each(["/register", "/verify-email", "/forgot-password"])("leaves the public auth page %s where it is", async (path) => {
    renderApp(path);

    await screen.findByRole("heading");
    expect(screen.getByTestId("location")).toHaveTextContent(path);
  });
});
