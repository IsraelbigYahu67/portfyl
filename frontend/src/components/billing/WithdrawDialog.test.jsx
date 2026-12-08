import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import WithdrawDialog from "./WithdrawDialog";

const mocks = vi.hoisted(() => ({
  withdrawFromContract: vi.fn(),
  fetchWithdrawalPreview: vi.fn(),
}));

vi.mock("../../api", () => ({
  withdrawFromContract: mocks.withdrawFromContract,
  fetchWithdrawalPreview: mocks.fetchWithdrawalPreview,
}));

vi.mock("../../auth/AuthProvider", () => ({
  useAuth: () => ({ user: { email: "alice@example.com", display_name: "Alice" } }),
}));

function mount(props = {}) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const handlers = { onClose: vi.fn(), onWithdrawn: vi.fn(), onStale: vi.fn() };
  render(
    <QueryClientProvider client={client}>
      <WithdrawDialog
        {...handlers}
        lastDay="2026-12-20"
        planName="Investor"
        orderedAt="2026-12-06T10:00:00+00:00"
        {...props}
      />
    </QueryClientProvider>
  );
  return handlers;
}

async function confirm() {
  const button = await screen.findByRole("button", { name: /^confirm withdrawal from the contract$/i });
  await waitFor(() => expect(button).toBeEnabled());
  fireEvent.click(button);
}

describe("WithdrawDialog", () => {
  beforeEach(() => {
    mocks.fetchWithdrawalPreview.mockReset().mockResolvedValue({
      withdrawal_open: true, refund_cents: 599, paid_cents: 599,
      currency: "eur", computed_at: "2026-12-08T12:00:00+00:00",
    });
    mocks.withdrawFromContract.mockReset().mockResolvedValue({
      withdrawal: {
        received_at: "2026-12-08T12:00:00+00:00", confirmation_sent: true,
        refunded: true, amount_cents: 599, currency: "eur",
      },
    });
  });

  it("says the subscription is cancelled and the workspace moves to Free when it was still running", async () => {
    mount({ subscriptionLive: true });
    expect(await screen.findByText(/your subscription is cancelled immediately/i)).toBeInTheDocument();
    await confirm();

    expect(await screen.findByText(/we cancelled your subscription and refunded .5\.99/i)).toBeInTheDocument();
    expect(screen.getByText(/now on the free plan/i)).toBeInTheDocument();
  });

  it("does not claim a cancellation or a move to Free when the subscription had already ended", async () => {
    mount({ subscriptionLive: false });
    await screen.findByText(/we refund the full amount you paid/i);
    expect(screen.queryByText(/your subscription is cancelled immediately/i)).not.toBeInTheDocument();
    await confirm();

    expect(await screen.findByText(/we refunded .5\.99\. the money returns to your original payment method/i)).toBeInTheDocument();
    expect(screen.queryByText(/we cancelled your subscription/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/free plan/i)).not.toBeInTheDocument();
    expect(screen.getByText(/your workspace stays/i)).toBeInTheDocument();
  });

  it("uses the same honest wording when an ended subscription refunds an unknown amount", async () => {
    mocks.withdrawFromContract.mockResolvedValue({
      withdrawal: {
        received_at: "2026-12-08T12:00:00+00:00", confirmation_sent: true,
        refunded: true, amount_cents: null, currency: "eur",
      },
    });
    mount({ subscriptionLive: false });
    await confirm();

    expect(await screen.findByText(/we refunded your payment\. the money returns/i)).toBeInTheDocument();
    expect(screen.queryByText(/we cancelled your subscription/i)).not.toBeInTheDocument();
  });

  it("keeps the success text of an ended subscription after the parent refreshes its props", async () => {
    // The outcome is captured when the withdrawal is sent, not read from the
    // props afterwards (the billing status refresh flips subscriptionLive).
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const handlers = { onClose: vi.fn(), onWithdrawn: vi.fn(), onStale: vi.fn() };
    const view = render(
      <QueryClientProvider client={client}>
        <WithdrawDialog {...handlers} lastDay="2026-12-20" planName="Investor" subscriptionLive />
      </QueryClientProvider>
    );
    await confirm();
    await screen.findByText(/we cancelled your subscription and refunded/i);
    view.rerender(
      <QueryClientProvider client={client}>
        <WithdrawDialog {...handlers} lastDay="2026-12-20" planName="Investor" subscriptionLive={false} />
      </QueryClientProvider>
    );
    expect(screen.getByText(/we cancelled your subscription and refunded/i)).toBeInTheDocument();
  });
});
