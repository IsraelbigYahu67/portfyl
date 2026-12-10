import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import Admin from "./Admin";

const mocks = vi.hoisted(() => ({
  user: { is_admin: true },
  fetchAdminOverview: vi.fn(),
  fetchAdminFirstValue: vi.fn(),
  fetchAdminHealth: vi.fn(),
  fetchAdminUsers: vi.fn(),
}));

vi.mock("../auth/AuthProvider", () => ({ useAuth: () => ({ user: mocks.user }) }));
vi.mock("../admin/adminApi", () => ({
  fetchAdminOverview: mocks.fetchAdminOverview,
  fetchAdminFirstValue: mocks.fetchAdminFirstValue,
  fetchAdminHealth: mocks.fetchAdminHealth,
  fetchAdminUsers: mocks.fetchAdminUsers,
}));

const OVERVIEW = {
  users: { total: 12, new_7d: 3, new_30d: 9, disabled: 0 },
  workspaces: { total: 12, truncated: false },
  plans: { distribution: { free: 8, investor: 3, pro: 1 }, sources: { free: 8, trial: 1 }, subscription_status: { active: 4 } },
  trials: { active: 1 },
};
const FIRST_VALUE = {
  definition: "Time from workspace creation to the earlier of the first import and the first broker.",
  windows: [
    { window_days: 30, cohort: 10, reached: 7, never_reached: 3, median_hours: 4.5, p90_hours: 30 },
    { window_days: 90, cohort: 12, reached: 9, never_reached: 3, median_hours: null, p90_hours: null },
  ],
};
const HEALTH = {
  database: { status: "ok" },
  scheduler: { status: "degraded", jobs: { alerts: { status: "stale", last_success_at: "2026-12-10T08:00:00+00:00" } } },
  providers: { yahoo: { status: "unknown" } },
  turnstile: { status: "ok" },
  backlog: {
    stripe_events: { received: 0, failed: 2, quarantined: 1 },
    erasure_records_pending_stripe: 0,
    notification_outbox: { pending: 5, failed: 0 },
    broker_sync_runs_open: 1,
    broker_connections_needing_attention: 0,
  },
};
const USERS = (page) => ({
  page,
  page_size: 25,
  total: 30,
  items: [{
    id: `id-${page}`, email_masked: `p${page}***@example.com`, email_verified: true, created_at: "2026-12-01T10:00:00+00:00",
    disabled: false, plan: "pro", plan_source: "trial", last_seen_at: null,
  }],
});

function renderAdmin() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <Admin />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  mocks.user = { is_admin: true };
  mocks.fetchAdminOverview.mockResolvedValue(OVERVIEW);
  mocks.fetchAdminFirstValue.mockResolvedValue(FIRST_VALUE);
  mocks.fetchAdminHealth.mockResolvedValue(HEALTH);
  mocks.fetchAdminUsers.mockImplementation((page) => Promise.resolve(USERS(page)));
});

describe("Admin page", () => {
  it("shows the overview, time to first value, health and users", async () => {
    renderAdmin();

    expect(await screen.findByText("Trials active")).toBeInTheDocument();
    expect(screen.getAllByText("12", { selector: "dd" })).toHaveLength(2); // users and workspaces
    expect(await screen.findByText("4.5 h")).toBeInTheDocument();
    expect(screen.getByText("30 h")).toBeInTheDocument();
    expect(await screen.findByText("alerts")).toBeInTheDocument();
    expect(screen.getByText("Stripe events failed")).toBeInTheDocument();
    expect(await screen.findByText("p1***@example.com")).toBeInTheDocument();
  });

  it("pages through the users", async () => {
    renderAdmin();
    await screen.findByText("p1***@example.com");

    fireEvent.click(screen.getByRole("button", { name: "Next" }));

    await waitFor(() => expect(mocks.fetchAdminUsers).toHaveBeenCalledWith(2, 25));
    expect(await screen.findByText("p2***@example.com")).toBeInTheDocument();
  });

  it("shows the ordinary not-found screen and asks the server for nothing when the user is not an admin", () => {
    mocks.user = { is_admin: false };
    renderAdmin();

    expect(screen.getByText("This page doesn't exist")).toBeInTheDocument();
    expect(mocks.fetchAdminOverview).not.toHaveBeenCalled();
    expect(mocks.fetchAdminHealth).not.toHaveBeenCalled();
  });

  it("shows not-found when the server answers 404", async () => {
    mocks.fetchAdminOverview.mockRejectedValue({ response: { status: 404 } });
    renderAdmin();

    expect(await screen.findByText("This page doesn't exist")).toBeInTheDocument();
  });
});
