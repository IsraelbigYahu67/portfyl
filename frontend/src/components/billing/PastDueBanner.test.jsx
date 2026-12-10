import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { fetchBillingStatus, openBillingPortal } from "../../api";
import PastDueBanner from "./PastDueBanner";

vi.mock("../../api", () => ({ fetchBillingStatus: vi.fn(), openBillingPortal: vi.fn() }));
vi.mock("../../auth/AuthProvider", () => ({
  useAuth: () => ({ currentWorkspace: { id: "ws-1" } }),
}));

const originalLocation = window.location;

function renderBanner() {
  const queryClient = new QueryClient();
  return render(
    <QueryClientProvider client={queryClient}>
      <PastDueBanner />
    </QueryClientProvider>,
  );
}

const pastDue = (overrides = {}) => ({
  plan: "pro",
  source: "subscription",
  can_manage_billing: true,
  subscription: {
    plan: "pro",
    status: "past_due",
    grace_ends_at: "2026-12-20T12:00:00+00:00",
    ...overrides,
  },
});

beforeEach(() => {
  vi.clearAllMocks();
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { ...originalLocation, assign: vi.fn() },
  });
});

afterEach(() => {
  window.sessionStorage.clear();
  Object.defineProperty(window, "location", { configurable: true, value: originalLocation });
});

describe("PastDueBanner", () => {
  it("tells the owner the payment failed, with the deadline and a way to fix it", async () => {
    fetchBillingStatus.mockResolvedValue(pastDue());
    openBillingPortal.mockResolvedValue({ url: "https://billing.stripe.test/p" });
    renderBanner();

    expect(await screen.findByRole("status")).toHaveTextContent(
      "Your last payment failed. Update your payment method by December 20, 2026 to keep your plan.",
    );
    fireEvent.click(screen.getByRole("button", { name: "Update payment method" }));

    await waitFor(() => expect(window.location.assign).toHaveBeenCalledWith("https://billing.stripe.test/p"));
  });

  it("copes with a missing deadline", async () => {
    fetchBillingStatus.mockResolvedValue(pastDue({ grace_ends_at: null }));
    renderBanner();

    expect(await screen.findByText("Your last payment failed. Update your payment method to keep your plan.")).toBeInTheDocument();
  });

  it("tells a non-owner that the owner must update the payment method, without a button", async () => {
    fetchBillingStatus.mockResolvedValue({ ...pastDue(), can_manage_billing: false });
    renderBanner();

    expect(await screen.findByText(/The workspace owner needs to update the payment method by December 20, 2026/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Update payment method" })).not.toBeInTheDocument();
  });

  it("reports a portal that cannot be opened", async () => {
    fetchBillingStatus.mockResolvedValue(pastDue());
    openBillingPortal.mockRejectedValue(new Error("network"));
    renderBanner();

    fireEvent.click(await screen.findByRole("button", { name: "Update payment method" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("The payment page could not be opened");
    expect(window.location.assign).not.toHaveBeenCalled();
  });

  it("can be hidden for the session only", async () => {
    fetchBillingStatus.mockResolvedValue(pastDue());
    const first = renderBanner();

    fireEvent.click(await screen.findByRole("button", { name: "Hide payment notice for now" }));
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
    expect(window.localStorage.length).toBe(0);
    first.unmount();

    // Same session: still hidden. A new session (cleared sessionStorage): back.
    const second = renderBanner();
    await waitFor(() => expect(fetchBillingStatus).toHaveBeenCalledTimes(2));
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
    second.unmount();

    window.sessionStorage.clear();
    renderBanner();
    expect(await screen.findByRole("status")).toBeInTheDocument();
  });

  it("shows for the top-level past_due flag even when the subscription block is thin", async () => {
    fetchBillingStatus.mockResolvedValue({
      plan: "pro",
      can_manage_billing: true,
      past_due: true,
      subscription: { plan: "pro", status: "active", grace_ends_at: "2026-12-20T12:00:00+00:00" },
    });
    renderBanner();

    expect(await screen.findByRole("button", { name: "Update payment method" })).toBeInTheDocument();
  });

  it("stays hidden when past_due is explicitly false", async () => {
    fetchBillingStatus.mockResolvedValue({
      plan: "pro",
      can_manage_billing: true,
      past_due: false,
      subscription: { plan: "pro", status: "active" },
    });
    const { container } = renderBanner();

    await waitFor(() => expect(fetchBillingStatus).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it.each([
    ["active", { status: "active" }],
    ["no subscription", null],
  ])("renders nothing for %s", async (_name, subscription) => {
    fetchBillingStatus.mockResolvedValue({
      plan: "free",
      can_manage_billing: true,
      subscription: subscription && { plan: "pro", ...subscription },
    });
    const { container } = renderBanner();

    await waitFor(() => expect(fetchBillingStatus).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it("renders nothing and throws nothing when the status cannot be loaded", async () => {
    fetchBillingStatus.mockRejectedValue(new Error("network"));
    const { container } = renderBanner();

    await waitFor(() => expect(fetchBillingStatus).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });
});
