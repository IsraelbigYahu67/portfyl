import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render as rtlRender, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  cancelSubscription,
  changePlan,
  fetchBillingStatus,
  fetchDowngradePreview,
  fetchTestPlan,
  fetchWithdrawalPreview,
  openBillingPortal,
  startCheckout,
  updateTestPlan,
  withdrawFromContract,
} from "../api";
import { I18nProvider } from "../i18n/I18nProvider";
import Pricing from "./Pricing";


vi.mock("../api", () => ({
  cancelSubscription: vi.fn(),
  changePlan: vi.fn(),
  confirmCheckout: vi.fn(),
  fetchBillingStatus: vi.fn(),
  fetchDowngradePreview: vi.fn(),
  fetchTestPlan: vi.fn(),
  fetchWithdrawalPreview: vi.fn(),
  openBillingPortal: vi.fn(),
  startCheckout: vi.fn(),
  updateTestPlan: vi.fn(),
  withdrawFromContract: vi.fn(),
}));

// The withdrawal form prefills the name and the e-mail from the signed-in user.
vi.mock("../auth/AuthProvider", () => ({
  useAuth: () => ({ user: { display_name: "Jana Nováková", email: "jana@example.com" } }),
}));

let queryClient;

// The confirming button stays disabled until the refunded and the retained
// amount are on screen, so wait for them before using it.
async function confirmWithdrawalButton(dialog) {
  await within(dialog).findByText(/We refund you/);
  return within(dialog).getByRole("button", { name: "Confirm withdrawal from the contract" });
}

function render(ui) {
  queryClient = new QueryClient();
  return rtlRender(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

function billingStatus(overrides = {}) {
  return {
    plan: "free",
    source: "free",
    billing_enabled: true,
    can_manage_billing: true,
    has_billing_account: false,
    prices: { currency: "eur", monthly_cents: { investor: 599, pro: 999 } },
    subscription: null,
    withdrawal_window: null,
    ...overrides,
  };
}

// The server's withdrawal window: a paid order inside the 14-day period that
// was not withdrawn yet. `last_day` is the day to show; `ends_at` is not shown.
function withdrawalWindow(overrides = {}) {
  return {
    open: true,
    plan: "investor",
    ordered_at: "2026-12-01T12:00:00+00:00",
    ends_at: "2026-12-16T23:00:00+00:00",
    last_day: "2026-12-15",
    subscription_live: true,
    ...overrides,
  };
}

function subscribed(plan, subscriptionOverrides = {}, statusOverrides = {}) {
  return billingStatus({
    plan,
    source: "subscription",
    has_billing_account: true,
    subscription: {
      plan,
      status: "active",
      current_period_end: "2026-12-28T12:00:00+00:00",
      cancel_at_period_end: false,
      grace_ends_at: null,
      scheduled_plan: null,
      scheduled_change_at: null,
      ordered_at: "2026-12-01T12:00:00+00:00",
      withdrawal_ends_at: "2026-12-15T12:00:00+00:00",
      withdrawal_open: false,
      ...subscriptionOverrides,
    },
    ...statusOverrides,
  });
}

const originalLocation = window.location;

beforeEach(() => {
  vi.clearAllMocks();
  fetchDowngradePreview.mockResolvedValue({ current_plan: "pro", target_plan: "free", lost_capabilities: [], read_only: [] });
  fetchWithdrawalPreview.mockResolvedValue({
    withdrawal_open: true, refund_cents: 450, retained_cents: 149, paid_cents: 599,
    currency: "eur", computed_at: "2026-12-05T10:00:00+00:00",
  });
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { ...originalLocation, assign: vi.fn(), search: "", pathname: "/pricing" },
  });
});

afterEach(() => {
  Object.defineProperty(window, "location", { configurable: true, value: originalLocation });
});


describe("order button, plan limits and terms (roadmap 112, 134)", () => {
  it("reads exactly 'Order with obligation to pay' and names the plan for screen readers only", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    render(<Pricing />);

    const pro = within(await screen.findByRole("region", { name: "Pro" }));
    const button = pro.getByRole("button", { name: "Order with obligation to pay (Pro plan)" });
    // The visible text is the legally required wording, nothing more.
    expect(button.querySelector("span:not(.sr-only)").firstChild.textContent).toBe("Order with obligation to pay");
    expect(button.querySelector(".sr-only")).toHaveTextContent("(Pro plan)");
    expect(screen.queryByText("Upgrade to Pro")).not.toBeInTheDocument();
  });

  it("sends the app language to checkout", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    startCheckout.mockResolvedValue({ url: "https://checkout.stripe.test/cs_9" });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("checkbox", { name: /start immediately/i }));
    fireEvent.click(screen.getByRole("button", { name: "Order with obligation to pay (Investor plan)" }));

    await waitFor(() => expect(startCheckout).toHaveBeenCalledWith("investor", "en", true));
  });

  it("shows the price, the automatic renewal, how to cancel and the terms right above each order button", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    render(<Pricing />);

    for (const [name, price] of [["Investor", "€5.99"], ["Pro", "€9.99"]]) {
      const card = within(await screen.findByRole("region", { name }));
      const button = card.getByRole("button", { name: new RegExp(`Order with obligation to pay \\(${name} plan\\)`) });
      const disclosure = card.getByText(
        `${name}: ${price} per month, VAT included. The subscription renews automatically every month at the same price until you cancel it (at any time on the Plans page, effective at the end of the paid month). There is no minimum commitment period. You pay by card through Link.`,
      );
      // The disclosure sits in the same card, before the button.
      expect(button.compareDocumentPosition(disclosure) & Node.DOCUMENT_POSITION_PRECEDING).toBeTruthy();
      const link = card.getByRole("link", { name: "Terms of Service" });
      expect(button.compareDocumentPosition(link) & Node.DOCUMENT_POSITION_PRECEDING).toBeTruthy();
      expect(link).toHaveAttribute("href", "/terms?lang=en");
      expect(link).toHaveAttribute("target", "_blank");
    }
    // The free plan has nothing to order, so no disclosure.
    const free = within(screen.getByRole("region", { name: "Free" }));
    expect(free.queryByRole("link", { name: "Terms of Service" })).not.toBeInTheDocument();
    expect(free.queryByText(/renews automatically/)).not.toBeInTheDocument();
  });

  it("names Portfyl as the seller and the payment partner as merchant of record", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    render(<Pricing />);

    expect(await screen.findByText(/You buy from Portfyl \(the operator named in the Terms of Service\)\. Payments, invoices and tax are handled by our payment partner Stripe \(Link\) as merchant of record/)).toBeInTheDocument();
    expect(screen.queryByText(/seller of record/i)).not.toBeInTheDocument();
  });

  it("does not send consent when the checkbox is not ticked", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    render(<Pricing />);

    const button = await screen.findByRole("button", { name: "Order with obligation to pay (Pro plan)" });
    expect(button).toBeDisabled();
    fireEvent.click(button);
    expect(startCheckout).not.toHaveBeenCalled();
  });

  it("does not show the terms link to a subscriber or to a non-owner", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor"));
    const first = render(<Pricing />);
    await screen.findByText(/Your subscription: Investor/);
    expect(screen.queryByRole("link", { name: "Terms of Service" })).not.toBeInTheDocument();
    first.unmount();

    fetchBillingStatus.mockResolvedValue(billingStatus({ can_manage_billing: false }));
    render(<Pricing />);
    await screen.findByText(/Only the workspace owner/);
    expect(screen.queryByRole("link", { name: "Terms of Service" })).not.toBeInTheDocument();
  });

  it("marks Investor as recommended, once", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    render(<Pricing />);

    await screen.findByRole("region", { name: "Investor" });
    expect(within(screen.getByRole("region", { name: "Investor" })).getByText("Recommended")).toBeInTheDocument();
    expect(screen.getAllByText("Recommended")).toHaveLength(1);
  });

  it("highlights the recommended card itself, not only its badge", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    render(<Pricing />);

    const investor = await screen.findByRole("region", { name: "Investor" });
    expect(investor).toHaveAttribute("data-recommended", "true");
    expect(investor.className).toContain("outline-brand");
    expect(screen.getByRole("region", { name: "Pro" })).not.toHaveAttribute("data-recommended");
  });

  it.each([
    ["Free", ["1", "0", "3", "1", "Manual import"]],
    ["Investor", ["5", "2", "20", "5", "Daily"]],
    ["Pro", ["15", "5", "100", "50", "Every 6 hours"]],
  ])("shows the %s limits", async (name, values) => {
    fetchBillingStatus.mockResolvedValue(billingStatus());
    render(<Pricing />);

    const list = within(await screen.findByRole("region", { name })).getByText("Portfolios").closest("dl");
    const labels = ["Portfolios", "Broker connections", "Alerts", "Watchlists", "Sync"];
    labels.forEach((label, index) => {
      const term = within(list).getByText(label);
      expect(term.nextElementSibling).toHaveTextContent(values[index]);
    });
  });
});


describe("withdrawing from the contract (roadmap 111)", () => {
  const open = (overrides = {}) => subscribed("investor", { withdrawal_open: true }, { withdrawal_window: withdrawalWindow(), ...overrides });

  it("offers the button to the owner while the server says the window is open", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    render(<Pricing />);

    expect(await screen.findByRole("button", { name: "Withdraw from the contract here" })).toBeInTheDocument();
    expect(screen.getByText(/You can withdraw from the contract until December 15, 2026\./)).toBeInTheDocument();
    // Pro-rata model: the full amount is not promised.
    expect(screen.getByText(/A proportionate part of the price for the time you used the subscription is deducted from the refund/)).toBeInTheDocument();
    expect(screen.queryByText(/get the full amount back/)).not.toBeInTheDocument();
  });

  it("shows the card with the button at the top of the page, right below the Link notice", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    render(<Pricing />);

    const button = await screen.findByRole("button", { name: "Withdraw from the contract here" });
    const notice = screen.getByText("Secure payments through Link");
    const firstPlan = screen.getByRole("region", { name: "Free" });
    expect(notice.compareDocumentPosition(button) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(button.compareDocumentPosition(firstPlan) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("keeps the button while the subscription is cancelled at the period end", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed(
      "investor",
      { withdrawal_open: true, cancel_at_period_end: true },
      { withdrawal_window: withdrawalWindow() },
    ));
    render(<Pricing />);

    expect(await screen.findByRole("button", { name: "Withdraw from the contract here" })).toBeEnabled();
    expect(screen.getByText(/Cancelled\. Your plan stays active until December 28, 2026/)).toBeInTheDocument();
    expect(screen.getByText(/You can withdraw from the contract until December 15, 2026/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Manage subscription" })).toBeInTheDocument();
  });

  it("keeps the button after the subscription ended and the workspace is on Free", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus({
      has_billing_account: true,
      withdrawal_window: withdrawalWindow({ plan: "pro", subscription_live: false }),
    }));
    render(<Pricing />);

    expect(await screen.findByRole("button", { name: "Withdraw from the contract here" })).toBeEnabled();
    expect(screen.getByText("Your subscription: Pro")).toBeInTheDocument();
    expect(screen.getByText("This subscription has ended. You can still withdraw from the contract during the 14-day period.")).toBeInTheDocument();
    // The deadline is the server's calendar day, not a time zone dependent instant.
    expect(screen.getByText(/You can withdraw from the contract until December 15, 2026\./)).toBeInTheDocument();
    // A billing customer still has the portal (invoices, payment method).
    expect(screen.getByRole("button", { name: "Manage subscription" })).toBeInTheDocument();
    // The plan cards are unchanged: Free is the current plan.
    expect(within(screen.getByRole("region", { name: "Free" })).getByRole("button", { name: "Current plan" })).toBeDisabled();
  });

  it("offers no portal button when there is neither a subscription nor a billing account", async () => {
    fetchBillingStatus.mockResolvedValue(billingStatus({ withdrawal_window: withdrawalWindow({ subscription_live: false }) }));
    render(<Pricing />);

    expect(await screen.findByRole("button", { name: "Withdraw from the contract here" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Manage subscription" })).not.toBeInTheDocument();
  });

  it("keeps the withdrawal entry point on the billing area, outside any menu, labelled exactly", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    render(<Pricing />);

    const button = await screen.findByRole("button", { name: "Withdraw from the contract here" });
    expect(button).toBeEnabled();
    expect(button.closest("[role=menu]")).toBeNull();
    expect(button).toHaveTextContent(/^Withdraw from the contract here$/);
  });

  it.each([
    ["the window is closed", subscribed("investor", { withdrawal_open: false })],
    // The page follows `withdrawal_window`, not the subscription's own flag.
    ["the server sends no withdrawal window", subscribed("investor", { withdrawal_open: true })],
    ["the caller is not the owner", open({ can_manage_billing: false })],
    ["the caller is not the owner and the subscription ended", billingStatus({ can_manage_billing: false, withdrawal_window: withdrawalWindow({ subscription_live: false }) })],
    ["there is no subscription and no window", billingStatus()],
  ])("hides the button when %s", async (_name, status) => {
    fetchBillingStatus.mockResolvedValue(status);
    render(<Pricing />);

    await screen.findByRole("region", { name: "Free" });
    expect(screen.queryByRole("button", { name: "Withdraw from the contract here" })).not.toBeInTheDocument();
    expect(screen.queryByText(/You can withdraw from the contract until/)).not.toBeInTheDocument();
  });

  it("explains the consequences in a labelled dialog and closes on Escape", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));

    // The title is the entry button's own label.
    const dialog = await screen.findByRole("dialog", { name: "Withdraw from the contract here" });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(within(dialog).getByText("Your subscription is cancelled immediately.")).toBeInTheDocument();
    expect(within(dialog).getByText(/We refund the amount you paid minus a proportionate part for the time you have used the subscription/)).toBeInTheDocument();
    expect(await within(dialog).findByText(/We refund you .4\.50 and keep .1\.49 for the time you used the subscription/)).toBeInTheDocument();
    expect(within(dialog).getByText(/The workspace moves to the Free plan right away/)).toBeInTheDocument();
    expect(within(dialog).getByText("You can withdraw until December 15, 2026.")).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Keep my subscription" })).toHaveFocus();
    // The withdrawal form: name and e-mail prefilled, the contract read-only.
    expect(within(dialog).getByLabelText("Your name")).toHaveValue("Jana Nováková");
    expect(within(dialog).getByLabelText("E-mail for the confirmation")).toHaveValue("jana@example.com");
    expect(within(dialog).getByText("Investor plan, ordered on December 1, 2026")).toBeInTheDocument();
    expect((await confirmWithdrawalButton(dialog))).toBeEnabled();

    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(withdrawFromContract).not.toHaveBeenCalled();
  });

  it("withdraws, shows the refunded amount and refreshes the billing queries", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    withdrawFromContract.mockResolvedValue({
      ...billingStatus(),
      withdrawal: { refunded: true, amount_cents: 599, currency: "eur", received_at: "2026-12-10T09:30:15Z" },
    });
    render(<Pricing />);
    const invalidate = vi.spyOn(queryClient, "invalidateQueries");

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click((await confirmWithdrawalButton(dialog)));

    await waitFor(() => expect(withdrawFromContract).toHaveBeenCalledWith("en", { fullName: "Jana Nováková", contactEmail: "jana@example.com" }));
    expect(await within(dialog).findByText(/Your withdrawal was received on December 10, 2026/)).toBeInTheDocument();
    expect(within(dialog).getByText("We have sent a confirmation of your withdrawal to jana@example.com.")).toBeInTheDocument();
    expect(await within(dialog).findByText(/we cancelled your subscription and refunded .*5\.99/i)).toBeInTheDocument();
    expect(within(dialog).getByText(/Your workspace stays and is now on the Free plan/)).toBeInTheDocument();
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ["billing-status"] });
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ["plan-capabilities"] });
    // The page already reflects Free: no subscription card, no withdraw button.
    expect(screen.queryByText(/Your subscription: Investor/)).not.toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Close" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  it("keeps the confirm button disabled until the amounts are shown, and says what was retained", async () => {
    let release;
    fetchWithdrawalPreview.mockReset().mockReturnValue(new Promise((resolve) => { release = resolve; }));
    fetchBillingStatus.mockResolvedValue(open());
    withdrawFromContract.mockResolvedValue({
      ...billingStatus(),
      withdrawal: { refunded: true, amount_cents: 450, retained_cents: 149, currency: "eur", received_at: "2026-12-10T09:30:15Z" },
    });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    const dialog = await screen.findByRole("dialog");
    await within(dialog).findByText(/Calculating your refund/);
    expect(within(dialog).getByRole("button", { name: "Confirm withdrawal from the contract" })).toBeDisabled();

    release({ withdrawal_open: true, refund_cents: 450, retained_cents: 149, paid_cents: 599, currency: "eur", computed_at: "2026-12-05T10:00:00+00:00" });
    fireEvent.click(await confirmWithdrawalButton(dialog));
    expect(await within(dialog).findByText(/We kept .1\.49 for the time you used the subscription/)).toBeInTheDocument();
    expect(within(dialog).getByText(/refunded .*4\.50/)).toBeInTheDocument();
  });

  it("cannot confirm when the amounts could not be calculated", async () => {
    fetchWithdrawalPreview.mockReset().mockRejectedValue({ response: { status: 502 } });
    fetchBillingStatus.mockResolvedValue(open());
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    const dialog = await screen.findByRole("dialog");
    expect(await within(dialog).findByText(/could not calculate your refund/i)).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Confirm withdrawal from the contract" })).toBeDisabled();
    expect(withdrawFromContract).not.toHaveBeenCalled();
  });

  it("sends the name and e-mail the person typed", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    withdrawFromContract.mockResolvedValue({
      ...billingStatus(),
      withdrawal: { refunded: true, amount_cents: 599, currency: "eur", received_at: "2026-12-10T09:30:15Z" },
    });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.change(within(dialog).getByLabelText("Your name"), { target: { value: "Petr Novák" } });
    fireEvent.change(within(dialog).getByLabelText("E-mail for the confirmation"), { target: { value: "petr@example.org" } });
    fireEvent.click((await confirmWithdrawalButton(dialog)));

    await waitFor(() => expect(withdrawFromContract).toHaveBeenCalledWith("en", { fullName: "Petr Novák", contactEmail: "petr@example.org" }));
    expect(await within(dialog).findByText("We have sent a confirmation of your withdrawal to petr@example.org.")).toBeInTheDocument();
  });

  it("does not send an e-mail address that is not one", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.change(within(dialog).getByLabelText("E-mail for the confirmation"), { target: { value: "not-an-address" } });
    fireEvent.click((await confirmWithdrawalButton(dialog)));

    expect(await within(dialog).findByText("Enter a valid e-mail address for the confirmation.")).toBeInTheDocument();
    expect(withdrawFromContract).not.toHaveBeenCalled();
  });

  it("still confirms receipt when the server sends no timestamp", async () => {
    fetchBillingStatus.mockResolvedValue(open());
    withdrawFromContract.mockResolvedValue({ ...billingStatus(), withdrawal: { refunded: true, amount_cents: 599, currency: "eur" } });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click((await confirmWithdrawalButton(dialog)));

    expect(await within(dialog).findByText("Your withdrawal was received.")).toBeInTheDocument();
  });

  it("tells the user when the 14 days ended meanwhile and re-reads the status", async () => {
    fetchBillingStatus.mockResolvedValueOnce(open());
    withdrawFromContract.mockRejectedValue({
      response: { status: 409, data: { detail: { code: "withdrawal_window_closed" } } },
    });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    fetchBillingStatus.mockResolvedValue(subscribed("investor", { withdrawal_open: false }));
    fireEvent.click((await confirmWithdrawalButton(await screen.findByRole("dialog"))));

    const dialog = screen.getByRole("dialog");
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("The 14-day withdrawal period has ended, so no refund applies");
    await waitFor(() => expect(fetchBillingStatus).toHaveBeenCalledTimes(2));
    expect(within(dialog).queryByRole("button", { name: "Confirm withdrawal from the contract" })).not.toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole("button", { name: "Withdraw from the contract here" })).not.toBeInTheDocument());
  });

  it.each([
    [503, "subscription_refund_failed", /Nothing was changed, so you can safely try again/],
    [502, "payment_provider_unavailable", /payment provider is not reachable/],
    [403, "workspace_owner_required", /Only the workspace owner can withdraw/],
  ])("keeps the dialog open and says so on a %s (%s)", async (status, code, text) => {
    fetchBillingStatus.mockResolvedValue(open());
    withdrawFromContract.mockRejectedValue({ response: { status, data: { detail: { code } } } });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    fireEvent.click((await confirmWithdrawalButton(await screen.findByRole("dialog"))));

    expect(await within(screen.getByRole("dialog")).findByRole("alert")).toHaveTextContent(text);
    expect((await confirmWithdrawalButton(screen.getByRole("dialog")))).toBeEnabled();
  });

  it("says the contract was already withdrawn on a 409 withdrawal_already_done and re-reads the status", async () => {
    fetchBillingStatus.mockResolvedValueOnce(open());
    withdrawFromContract.mockRejectedValue({
      response: { status: 409, data: { detail: { code: "withdrawal_already_done" } } },
    });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
    fetchBillingStatus.mockResolvedValue(billingStatus());
    fireEvent.click((await confirmWithdrawalButton(await screen.findByRole("dialog"))));

    const dialog = screen.getByRole("dialog");
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("You have already withdrawn from this contract.");
    await waitFor(() => expect(fetchBillingStatus).toHaveBeenCalledTimes(2));
    expect(within(dialog).queryByRole("button", { name: "Confirm withdrawal from the contract" })).not.toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Close" })).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole("button", { name: "Withdraw from the contract here" })).not.toBeInTheDocument());
  });

  describe("without a live subscription", () => {
    const ended = () => billingStatus({
      has_billing_account: true,
      withdrawal_window: withdrawalWindow({ plan: "pro", subscription_live: false }),
    });

    it("does not claim that the subscription is cancelled or the workspace moved to Free now", async () => {
      fetchBillingStatus.mockResolvedValue(ended());
      render(<Pricing />);

      fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
      const dialog = await screen.findByRole("dialog", { name: "Withdraw from the contract here" });

      expect(within(dialog).queryByText("Your subscription is cancelled immediately.")).not.toBeInTheDocument();
      expect(within(dialog).queryByText(/moves to the Free plan right away/)).not.toBeInTheDocument();
      expect(within(dialog).getByText("Your workspace and data stay.")).toBeInTheDocument();
      expect(within(dialog).getByText(/We refund the amount you paid minus a proportionate part/)).toBeInTheDocument();
      expect(within(dialog).getByText("You can withdraw until December 15, 2026.")).toBeInTheDocument();
      expect(within(dialog).getByText("Pro plan, ordered on December 1, 2026")).toBeInTheDocument();
      // Nothing to keep: the first button just closes.
      expect(within(dialog).queryByRole("button", { name: "Keep my subscription" })).not.toBeInTheDocument();
      expect(within(dialog).getByRole("button", { name: "Close" })).toHaveFocus();
      expect(await confirmWithdrawalButton(dialog)).toBeEnabled();
    });

    it("withdraws and keeps the dialog open although the new status has no window any more", async () => {
      fetchBillingStatus.mockResolvedValue(ended());
      withdrawFromContract.mockResolvedValue({
        ...billingStatus(),
        withdrawal: { refunded: true, amount_cents: 450, retained_cents: 149, currency: "eur", received_at: "2026-12-10T09:30:15Z" },
      });
      render(<Pricing />);

      fireEvent.click(await screen.findByRole("button", { name: "Withdraw from the contract here" }));
      const dialog = await screen.findByRole("dialog");
      fireEvent.click(await confirmWithdrawalButton(dialog));

      await waitFor(() => expect(withdrawFromContract).toHaveBeenCalledTimes(1));
      expect(await within(dialog).findByText(/Your withdrawal was received on December 10, 2026/)).toBeInTheDocument();
      expect(screen.getByRole("dialog")).toBe(dialog);
      // The card is gone, the dialog's outcome stays until it is closed.
      expect(screen.queryByText("Your subscription: Pro")).not.toBeInTheDocument();
      expect(within(dialog).getByRole("button", { name: "Close" })).toBeInTheDocument();
    });
  });

  describe("labels (Directive 2011/83, Art. 11a)", () => {
    it("uses the exact English words for the entry button, the dialog title and the confirming button", async () => {
      fetchBillingStatus.mockResolvedValue(open());
      render(<Pricing />);

      const entry = await screen.findByRole("button", { name: "Withdraw from the contract here" });
      expect(entry).toHaveTextContent(/^Withdraw from the contract here$/);
      fireEvent.click(entry);

      const dialog = await screen.findByRole("dialog", { name: "Withdraw from the contract here" });
      expect(within(dialog).getByRole("heading", { level: 2 })).toHaveTextContent(/^Withdraw from the contract here$/);
      const confirm = await confirmWithdrawalButton(dialog);
      expect(confirm).toHaveTextContent(/^Confirm withdrawal from the contract$/);
    });

    it("uses the statutory Czech words", async () => {
      fetchBillingStatus.mockResolvedValue(open());
      render(<I18nProvider initial="cs"><Pricing /></I18nProvider>);

      const entry = await screen.findByRole("button", { name: "Zde odstoupit od smlouvy" });
      expect(entry).toHaveTextContent(/^Zde odstoupit od smlouvy$/);
      fireEvent.click(entry);

      const dialog = await screen.findByRole("dialog", { name: "Zde odstoupit od smlouvy" });
      const confirm = within(dialog).getByRole("button", { name: "Potvrdit odstoupení od smlouvy" });
      expect(confirm).toHaveTextContent(/^Potvrdit odstoupení od smlouvy$/);
      await waitFor(() => expect(confirm).toBeEnabled());
      // The deadline is the calendar day from the server, in Czech.
      expect(within(dialog).getByText("Odstoupit můžete do 15. prosince 2026.")).toBeInTheDocument();
    });
  });
});


describe("cancelling a subscription (roadmap 190, 129)", () => {
  const readOnlyPreview = {
    current_plan: "pro",
    target_plan: "free",
    lost_capabilities: ["broker_sync", "advanced_research", "custom_benchmarks"],
    read_only: [
      { resource: "portfolios", limit: 1, used: 3, read_only_count: 2 },
      { resource: "alerts", limit: 3, used: 10, read_only_count: 7 },
    ],
  };

  it("replaces the portal link with a dialog that shows the downgrade preview", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("pro"));
    fetchDowngradePreview.mockResolvedValue(readOnlyPreview);
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Cancel subscription" }));

    const dialog = await screen.findByRole("dialog", { name: "Cancel your subscription" });
    expect(fetchDowngradePreview).toHaveBeenCalledWith("free");
    expect(openBillingPortal).not.toHaveBeenCalled();
    expect(within(dialog).getByText(/Your plan stays active until December 28, 2026, then the workspace moves to Free/)).toBeInTheDocument();
    expect(await within(dialog).findByText("Automatic broker sync")).toBeInTheDocument();
    expect(within(dialog).getByText("Advanced research")).toBeInTheDocument();
    expect(within(dialog).getByText("Custom benchmarks")).toBeInTheDocument();
    expect(within(dialog).getByText("Portfolios")).toBeInTheDocument();
    expect(within(dialog).getByText("In use: 3, allowed: 1, read-only: 2")).toBeInTheDocument();
    expect(within(dialog).getByText("In use: 10, allowed: 3, read-only: 7")).toBeInTheDocument();
    expect(within(dialog).getByText(/stay visible and you can still delete them, but you can no longer edit or sync them/)).toBeInTheDocument();
  });

  it("says nothing becomes read-only when nothing is lost", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor"));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Cancel subscription" }));

    expect(await screen.findByText("Nothing in your workspace becomes read-only.")).toBeInTheDocument();
  });

  it("lets the person skip the question and cancel", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("pro"));
    cancelSubscription.mockResolvedValue(subscribed("pro", { cancel_at_period_end: true }));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Cancel subscription" }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("group", { name: "Why are you cancelling?" })).toBeInTheDocument();
    expect(within(dialog).getAllByRole("radio")).toHaveLength(8);
    fireEvent.click(within(dialog).getByRole("button", { name: "Skip and cancel subscription" }));

    await waitFor(() => expect(cancelSubscription).toHaveBeenCalledWith({ reason: undefined, comment: undefined, lang: "en" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await screen.findByRole("status")).toHaveTextContent(/Cancelled\. Your plan stays active until December 28, 2026/);
    // The Free card now shows the booked move instead of a second cancel action.
    expect(screen.queryByRole("button", { name: "Cancel subscription" })).not.toBeInTheDocument();
  });

  it("sends the chosen reason, and the comment only for 'Another reason'", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor"));
    cancelSubscription.mockResolvedValue(subscribed("investor", { cancel_at_period_end: true }));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Cancel subscription" }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).queryByLabelText("Tell us more (optional)")).not.toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("radio", { name: "It is too expensive" }));
    fireEvent.click(within(dialog).getByRole("radio", { name: "Another reason" }));
    fireEvent.change(within(dialog).getByLabelText("Tell us more (optional)"), { target: { value: "  Switching brokers  " } });
    expect(within(dialog).queryByRole("button", { name: "Skip and cancel subscription" })).not.toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel subscription" }));

    await waitFor(() => expect(cancelSubscription).toHaveBeenCalledWith({
      reason: "other",
      comment: "Switching brokers",
      lang: "en",
    }));
  });

  it("sends a plain reason without a comment", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor"));
    cancelSubscription.mockResolvedValue(subscribed("investor", { cancel_at_period_end: true }));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Cancel subscription" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("radio", { name: "A feature I need is missing" }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel subscription" }));

    await waitFor(() => expect(cancelSubscription).toHaveBeenCalledWith({
      reason: "missing_features",
      comment: undefined,
      lang: "en",
    }));
  });

  it("keeps the dialog open with an error when cancelling fails, and 'Keep my plan' closes it", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor"));
    cancelSubscription.mockRejectedValue({ response: { status: 502, data: { detail: { code: "payment_provider_unavailable" } } } });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Cancel subscription" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("button", { name: "Skip and cancel subscription" }));

    expect(await within(dialog).findByRole("alert")).toHaveTextContent("The payment provider is not reachable right now");
    fireEvent.click(within(dialog).getByRole("button", { name: "Keep my plan" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  it("still lets the person cancel when the preview cannot be loaded", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor"));
    fetchDowngradePreview.mockRejectedValue(new Error("network"));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Cancel subscription" }));

    expect(await screen.findByText(/We could not check what changes with this plan/)).toBeInTheDocument();
    expect(within(screen.getByRole("dialog")).getByRole("button", { name: "Skip and cancel subscription" })).toBeEnabled();
  });

  it("keeps payment-method management and resuming in the billing portal", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor", { cancel_at_period_end: true }));
    openBillingPortal.mockResolvedValue({ url: "https://billing.stripe.test/p" });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Manage subscription" }));

    await waitFor(() => expect(window.location.assign).toHaveBeenCalledWith("https://billing.stripe.test/p"));
  });
});


describe("downgrading Pro to Investor (roadmap 129)", () => {
  it("asks for confirmation with the preview before booking the switch", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("pro"));
    fetchDowngradePreview.mockResolvedValue({
      current_plan: "pro",
      target_plan: "investor",
      lost_capabilities: ["options", "polymarket"],
      read_only: [{ resource: "broker_connections", limit: 2, used: 4, read_only_count: 2 }],
    });
    changePlan.mockResolvedValue(subscribed("pro", { scheduled_plan: "investor", scheduled_change_at: "2026-12-28T12:00:00+00:00" }));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Switch to Investor from December 28, 2026" }));

    const dialog = await screen.findByRole("dialog", { name: "Switch to Investor?" });
    expect(changePlan).not.toHaveBeenCalled();
    expect(fetchDowngradePreview).toHaveBeenCalledWith("investor");
    expect(await within(dialog).findByText("Options")).toBeInTheDocument();
    expect(within(dialog).getByText("Polymarket")).toBeInTheDocument();
    expect(within(dialog).getByText("Broker connections")).toBeInTheDocument();
    expect(within(dialog).getByText("In use: 4, allowed: 2, read-only: 2")).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Switch to Investor" }));

    await waitFor(() => expect(changePlan).toHaveBeenCalledWith("investor"));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await screen.findByText(/Investor starts on December 28, 2026\. Until then you keep Pro/)).toBeInTheDocument();
  });

  it("books nothing when the person keeps the plan", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("pro"));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Switch to Investor from December 28, 2026" }));
    fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Keep my plan" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(changePlan).not.toHaveBeenCalled();
  });

  it("books an upgrade straight away, without a dialog or preview", async () => {
    fetchBillingStatus.mockResolvedValue(subscribed("investor"));
    changePlan.mockResolvedValue(subscribed("investor", { scheduled_plan: "pro", scheduled_change_at: "2026-12-28T12:00:00+00:00" }));
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Switch to Pro from December 28, 2026" }));

    await waitFor(() => expect(changePlan).toHaveBeenCalledWith("pro"));
    expect(fetchDowngradePreview).not.toHaveBeenCalled();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});


describe("downgrading in the private test switcher (roadmap 129)", () => {
  beforeEach(() => {
    fetchBillingStatus.mockResolvedValue(billingStatus({ billing_enabled: false }));
  });

  it("confirms a lower test plan with the preview first", async () => {
    fetchTestPlan.mockResolvedValue({ plan: "pro", switching_enabled: true, payments_enabled: false });
    updateTestPlan.mockResolvedValue({ plan: "free" });
    fetchDowngradePreview.mockResolvedValue({
      current_plan: "pro",
      target_plan: "free",
      lost_capabilities: ["broker_sync"],
      read_only: [],
    });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Use Free for testing" }));

    const dialog = await screen.findByRole("dialog", { name: "Switch to Free?" });
    expect(updateTestPlan).not.toHaveBeenCalled();
    expect(fetchDowngradePreview).toHaveBeenCalledWith("free");
    expect(await within(dialog).findByText("Automatic broker sync")).toBeInTheDocument();
    expect(within(dialog).getByText("Nothing in your workspace becomes read-only.")).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Switch to Free" }));

    await waitFor(() => expect(updateTestPlan).toHaveBeenCalledWith("free"));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  it("switches up without a dialog", async () => {
    fetchTestPlan.mockResolvedValue({ plan: "free", switching_enabled: true, payments_enabled: false });
    updateTestPlan.mockResolvedValue({ plan: "pro" });
    render(<Pricing />);

    fireEvent.click(await screen.findByRole("button", { name: "Use Pro for testing" }));

    await waitFor(() => expect(updateTestPlan).toHaveBeenCalledWith("pro"));
    expect(fetchDowngradePreview).not.toHaveBeenCalled();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
