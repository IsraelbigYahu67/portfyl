import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Check, Clock, CreditCard, FlaskConical, Gem, LoaderCircle, Sprout, TrendingUp } from "lucide-react";

import {
  cancelSubscription,
  changePlan,
  confirmCheckout,
  fetchBillingStatus,
  fetchTestPlan,
  openBillingPortal,
  startCheckout,
  updateTestPlan,
} from "../api";
import CheckoutDisclosure from "../components/billing/CheckoutDisclosure";
import DowngradeDialog from "../components/billing/DowngradeDialog";
import ImmediateStartConsent from "../components/billing/ImmediateStartConsent";
import WithdrawDialog from "../components/billing/WithdrawDialog";
import { calendarDayText } from "../components/billing/withdrawalFormat";
import { Badge } from "../components/ui/Badge";
import { msg, useI18n, useT } from "../i18n/I18nProvider";
import { BILLING_STATUS_KEY } from "../lib/billingStatusQuery";
import { billingErrorCode, longDate } from "../lib/billingFormat";
import { PLAN_PRICES_CENTS } from "../lib/planPrices";
import { trialMessage, trialState } from "../lib/trial";


// Monthly prices in euro cents, VAT included. In billing mode the backend's
// /billing/status prices win; these cover the no-payment test mode.
const PLANS = [
  {
    id: "free",
    name: "Free",
    icon: Sprout,
    tagline: msg("Track one portfolio and get to know Portfyl."),
    monthly: 0,
    limits: { portfolios: "1", brokerConnections: "0", alerts: "3", watchlists: "1", sync: msg("Manual import") },
    features: [msg("Unlimited positions and transactions")],
  },
  {
    id: "investor",
    name: "Investor",
    icon: TrendingUp,
    tagline: msg("For long-term investors with several accounts."),
    monthly: PLAN_PRICES_CENTS.investor,
    recommended: true,
    limits: { portfolios: "5", brokerConnections: "2", alerts: "20", watchlists: "5", sync: msg("Daily") },
    features: [msg("Complete analytics")],
  },
  {
    id: "pro",
    name: "Pro",
    icon: Gem,
    tagline: msg("For active investors who research deeply."),
    monthly: PLAN_PRICES_CENTS.pro,
    limits: { portfolios: "15", brokerConnections: "5", alerts: "100", watchlists: "50", sync: msg("Every 6 hours") },
    features: [msg("Complete analytics"), msg("Advanced research & custom benchmarks")],
  },
];

// Rows of the limits list on each plan card, in display order.
const LIMIT_ROWS = [
  ["portfolios", msg("Portfolios")],
  ["brokerConnections", msg("Broker connections")],
  ["alerts", msg("Alerts")],
  ["watchlists", msg("Watchlists")],
  ["sync", msg("Sync")],
];

const PLAN_ORDER = PLANS.map((plan) => plan.id);


function euro(cents) {
  return new Intl.NumberFormat("en", {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: cents === 0 ? 0 : 2,
  }).format(cents / 100);
}


function PlanCard({ plan, price, isCurrent, badge, action }) {
  const t = useT();
  const Icon = plan.icon;
  const headingId = `plan-${plan.id}-name`;

  return (
    <section
      aria-labelledby={headingId}
      data-recommended={plan.recommended ? "true" : undefined}
      className={`card flex flex-col p-6 ${
        isCurrent
          ? "outline outline-2 outline-offset-4 outline-brand"
          : plan.recommended
            ? "outline outline-1 outline-offset-4 outline-brand/60"
            : ""
      }`}
    >
      <div className="flex items-center justify-between gap-3">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-brand-light text-brand">
          <Icon size={20} aria-hidden="true" />
        </span>
        <div className="flex flex-wrap items-center justify-end gap-2">
          {plan.recommended && <Badge tone="info">{t("Recommended")}</Badge>}
          {badge}
        </div>
      </div>

      <h2 id={headingId} className="mt-4 text-lg font-bold">{plan.name}</h2>
      <p className="mt-1 text-sm text-muted md:min-h-[2.5rem]">{t(plan.tagline)}</p>

      <p className="mt-5 flex items-baseline gap-1.5">
        <span className="font-display text-4xl font-extrabold tracking-tight text-ink tnum">{euro(price)}</span>
        <span className="text-sm text-muted">{t("/ month")}</span>
      </p>
      <p className="financial-meta mt-1">{price > 0 ? t("VAT included, billed monthly") : " "}</p>

      <div className="my-5 h-px bg-hairline" aria-hidden="true" />

      <dl aria-label={t("{plan} plan limits", { plan: plan.name })} className="space-y-1.5 text-sm">
        {LIMIT_ROWS.map(([key, label]) => (
          <div key={key} className="flex items-baseline justify-between gap-3">
            <dt className="text-muted">{t(label)}</dt>
            <dd className="font-semibold text-ink tnum">{key === "sync" ? t(plan.limits.sync) : plan.limits[key]}</dd>
          </div>
        ))}
      </dl>

      <div className="my-5 h-px bg-hairline" aria-hidden="true" />

      <ul className="flex-1 space-y-2.5 text-sm">
        {plan.features.map((feature) => (
          <li key={feature} className="flex items-start gap-2.5">
            <span className="mt-px grid h-5 w-5 shrink-0 place-items-center rounded-full bg-brand-light text-brand">
              <Check size={12} strokeWidth={3} aria-hidden="true" />
            </span>
            {t(feature)}
          </li>
        ))}
      </ul>

      {action}
    </section>
  );
}


function PlanButton({ primary, disabled, busy, current, tight, onClick, children }) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      className={`${primary ? "btn-primary" : "btn-ghost"} ${tight ? "mt-3" : "mt-6"} flex min-h-11 w-full items-center justify-center gap-2 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60`}
    >
      {busy && <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />}
      {current && <Check size={16} aria-hidden="true" />}
      {children}
    </button>
  );
}


function Notice({ icon: Icon, title, children }) {
  return (
    <div className="flex items-start gap-3 rounded-2xl border border-hairline bg-surface-card-elevated px-5 py-4">
      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-brand-light text-brand">
        <Icon size={17} aria-hidden="true" />
      </span>
      <div>
        <p className="text-sm font-semibold">{title}</p>
        <div className="mt-0.5 text-sm text-muted">{children}</div>
      </div>
    </div>
  );
}


// The trial, in the page's own words: the countdown while it runs, why it
// ended, or that none was given. Renders nothing when there is no trial story.
function TrialNotice({ status }) {
  const { t, language } = useI18n();
  const state = trialState(status);
  if (state.phase === "none") return null;
  if (state.phase === "active") {
    return (
      <Notice icon={Clock} title={t("Pro trial until {date}", { date: longDate(state.endsAt, language) })}>
        {t("When the trial ends, the account moves to the Free plan unless you subscribe. Nothing is charged automatically.")}
      </Notice>
    );
  }
  return (
    <Notice icon={Clock} title={t("Trial")}>
      {trialMessage(state, t)}
    </Notice>
  );
}


function ErrorBanner({ message }) {
  if (!message) return null;
  return (
    <p role="alert" className="flex items-center gap-2 rounded-2xl border border-loss bg-surface-card px-5 py-3 text-sm font-medium text-loss">
      <AlertTriangle size={16} className="shrink-0" aria-hidden="true" />
      {message}
    </p>
  );
}


function TestPlans({ currentPlan, onPlanChanged }) {
  const t = useT();
  const [changingPlan, setChangingPlan] = useState(null);
  const [error, setError] = useState("");
  const [announcement, setAnnouncement] = useState("");
  // A lower plan is confirmed first, with what it takes away.
  const [downgrade, setDowngrade] = useState(null);

  const selectPlan = async (plan) => {
    setChangingPlan(plan.id);
    setError("");
    setAnnouncement("");
    try {
      const result = await updateTestPlan(plan.id);
      onPlanChanged(result.plan);
      setAnnouncement(t("{plan} is now active for this workspace.", { plan: plan.name }));
    } catch {
      setError(t("The plan could not be changed. Please try again."));
    } finally {
      setChangingPlan(null);
    }
  };

  const chooseTestPlan = (plan) => {
    const isDowngrade = currentPlan !== null && PLAN_ORDER.indexOf(plan.id) < PLAN_ORDER.indexOf(currentPlan);
    if (isDowngrade) setDowngrade(plan);
    else selectPlan(plan);
  };

  return (
    <>
      {downgrade && (
        <DowngradeDialog
          open
          targetPlan={downgrade.id}
          targetName={downgrade.name}
          title={t("Switch to {plan}?", { plan: downgrade.name })}
          description={t("The change takes effect immediately for this test workspace.")}
          confirmLabel={t("Switch to {plan}", { plan: downgrade.name })}
          keepLabel={t("Keep my plan")}
          busy={changingPlan !== null}
          onClose={() => setDowngrade(null)}
          onConfirm={async () => {
            await selectPlan(downgrade);
            setDowngrade(null);
          }}
        />
      )}
      <Notice icon={FlaskConical} title={t("Free plan switching during private testing")}>
        {t("Choose any plan below. No payment method, checkout, charge, or subscription will be created.")}
      </Notice>
      <ErrorBanner message={error} />
      <p aria-live="polite" className="sr-only">{announcement}</p>
      <div className="grid gap-6 md:grid-cols-3">
        {PLANS.map((plan) => {
          const isCurrent = currentPlan === plan.id;
          const isUpgrade = currentPlan !== null && PLAN_ORDER.indexOf(plan.id) > PLAN_ORDER.indexOf(currentPlan);
          return (
            <PlanCard
              key={plan.id}
              plan={plan}
              price={plan.monthly}
              isCurrent={isCurrent}
              badge={isCurrent && <Badge tone="brand">{t("Current test plan")}</Badge>}
              action={(
                <PlanButton
                  primary={isUpgrade}
                  disabled={currentPlan === null || isCurrent || changingPlan !== null}
                  busy={changingPlan === plan.id}
                  current={isCurrent}
                  onClick={() => chooseTestPlan(plan)}
                >
                  {isCurrent ? t("Active for testing") : t("Use {plan} for testing", { plan: plan.name })}
                </PlanButton>
              )}
            />
          );
        })}
      </div>
    </>
  );
}


function planName(id) {
  return PLANS.find((plan) => plan.id === id)?.name ?? id;
}


function subscriptionSummary(subscription, t, language) {
  if (!subscription) return null;
  const date = (iso) => longDate(iso, language);
  if (subscription.scheduled_plan && subscription.scheduled_change_at) {
    return t("{next} starts on {date}. Until then you keep {current}, with nothing extra to pay now.", {
      next: planName(subscription.scheduled_plan),
      date: date(subscription.scheduled_change_at),
      current: planName(subscription.plan),
    });
  }
  if (subscription.status === "past_due") {
    return subscription.grace_ends_at
      ? t("Your last payment failed. Update your payment method by {date} to keep your plan.", { date: date(subscription.grace_ends_at) })
      : t("Your last payment failed. Update your payment method to keep your plan.");
  }
  if (!subscription.current_period_end) return null;
  return subscription.cancel_at_period_end
    ? t("Cancelled. Your plan stays active until {date}, then the workspace moves to Free.", { date: date(subscription.current_period_end) })
    : t("Renews automatically on {date}.", { date: date(subscription.current_period_end) });
}


function PaidPlans({ status, onStatusChange, onWithdrawn, onRefresh }) {
  const { t, language } = useI18n();
  const [consented, setConsented] = useState(false);
  const [redirecting, setRedirecting] = useState(null);
  const [changing, setChanging] = useState(null);
  const [error, setError] = useState("");
  // The open confirm step, if any: { type: "withdraw" } | { type: "cancel" } |
  // { type: "downgrade", plan }. `dialogBusy` / `dialogError` belong to it.
  const [dialog, setDialog] = useState(null);
  const [dialogBusy, setDialogBusy] = useState(false);
  const [dialogError, setDialogError] = useState("");

  const subscription = status.subscription;
  const canManage = status.can_manage_billing;
  const prices = status.prices?.monthly_cents ?? {};
  const busy = redirecting !== null || changing !== null;
  const legalLang = language === "cs" ? "cs" : "en";

  const openDialog = (next) => {
    setDialogError("");
    setDialog(next);
  };
  const closeDialog = () => setDialog(null);

  const bookChange = async (plan) => {
    setChanging(plan.id);
    setError("");
    try {
      onStatusChange(await changePlan(plan.id));
    } catch {
      setError(t("The plan change could not be saved. Please try again."));
    } finally {
      setChanging(null);
    }
  };

  // Switching to a lower paid plan is confirmed first, with what it takes away.
  const requestChange = (plan) => {
    const lower = PLAN_ORDER.indexOf(plan.id) < PLAN_ORDER.indexOf(subscription?.plan);
    if (lower) openDialog({ type: "downgrade", plan });
    else bookChange(plan);
  };

  const confirmDowngrade = async (plan) => {
    setDialogBusy(true);
    setDialogError("");
    try {
      onStatusChange(await changePlan(plan.id));
      closeDialog();
    } catch {
      setDialogError(t("The plan change could not be saved. Please try again."));
    } finally {
      setDialogBusy(false);
    }
  };

  const confirmCancel = async ({ reason, comment }) => {
    setDialogBusy(true);
    setDialogError("");
    try {
      const next = await cancelSubscription({ reason, comment, lang: language });
      closeDialog();
      onStatusChange(next, subscriptionSummary(next.subscription, t, language) ?? t("Your subscription is cancelled."));
    } catch (err) {
      const code = billingErrorCode(err);
      if (code === "workspace_owner_required") {
        setDialogError(t("Only the workspace owner can cancel the subscription."));
      } else if (code === "no_active_subscription") {
        setDialogError(t("There is no active subscription to cancel."));
        onRefresh();
      } else if (code === "payment_provider_unavailable" || err?.response?.status === 502) {
        setDialogError(t("The payment provider is not reachable right now. Nothing was changed. Please try again in a moment."));
      } else {
        setDialogError(t("The subscription could not be cancelled. Please try again."));
      }
    } finally {
      setDialogBusy(false);
    }
  };

  const goTo = async (target, request) => {
    setRedirecting(target);
    setError("");
    try {
      const { url } = await request();
      window.location.assign(url);
    } catch {
      setError(t("The payment page could not be opened. Please try again."));
      setRedirecting(null);
    }
  };
  const openPortal = () => goTo("portal", openBillingPortal);
  const checkout = (plan) => goTo(plan.id, () => startCheckout(plan.id, language, consented));

  // The withdrawal button is driven by the server's `withdrawal_window`, which
  // stays set for the whole 14-day period: also after the customer cancelled
  // the subscription, after it ended, and when the workspace is on Free
  // (Directive 2011/83, Art. 11a). Only the owner can use it.
  const withdrawalWindow = status.withdrawal_window ?? null;
  const withdrawalOpen = canManage && withdrawalWindow?.open === true;
  const withdrawalDeadline = withdrawalOpen ? calendarDayText(withdrawalWindow.last_day, language) : null;
  const showSubscriptionCard = Boolean(subscription) || withdrawalOpen;
  // No live subscription but a window: the order is still withdrawable.
  const summary = subscription
    ? subscriptionSummary(subscription, t, language)
    : (withdrawalOpen ? t("This subscription has ended. You can still withdraw from the contract during the 14-day period.") : null);
  const periodEnd = longDate(subscription?.current_period_end, language);

  return (
    <>
      <Notice icon={CreditCard} title={t("Secure payments through Link")}>
        {t("You buy from Portfyl (the operator named in the Terms of Service). Payments, invoices and tax are handled by our payment partner Stripe (Link) as merchant of record. Portfyl never sees your card details.")}
      </Notice>

      {showSubscriptionCard && (
        <div className="card flex flex-col gap-4 p-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-semibold">
              {t("Your subscription: {plan}", { plan: planName(subscription ? subscription.plan : withdrawalWindow.plan) })}
            </p>
            {summary && <p className="mt-0.5 text-sm text-muted">{summary}</p>}
            {withdrawalDeadline && (
              <p className="mt-0.5 text-sm text-muted">
                {t("You can withdraw from the contract until {date}. If you withdraw, we refund the full amount you paid.", { date: withdrawalDeadline })}
              </p>
            )}
          </div>
          {canManage && (
            <div className="flex shrink-0 flex-col gap-2 sm:flex-row">
              {withdrawalOpen && (
                <button
                  type="button"
                  onClick={() => openDialog({ type: "withdraw", window: withdrawalWindow })}
                  disabled={busy}
                  className="btn-ghost flex min-h-11 items-center justify-center gap-2 px-5 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {t("Withdraw from the contract here")}
                </button>
              )}
              {(subscription || status.has_billing_account) && (
                <button
                  type="button"
                  onClick={openPortal}
                  disabled={busy}
                  className="btn-ghost flex min-h-11 items-center justify-center gap-2 px-5 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {redirecting === "portal" && <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />}
                  {t("Manage subscription")}
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {!subscription && canManage && (
        <ImmediateStartConsent checked={consented} onChange={setConsented} />
      )}
      {!canManage && (
        <p className="text-sm text-muted">{t("Only the workspace owner can change the plan or manage billing.")}</p>
      )}

      <ErrorBanner message={error} />

      <div className="grid gap-6 md:grid-cols-3">
        {PLANS.map((plan) => {
          const price = plan.id === "free" ? 0 : prices[plan.id] ?? plan.monthly;
          // A trial is not a plan the workspace pays for: its Pro card stays
          // buyable, so the visitor can convert.
          const onTrial = status.source === "trial";
          const isCurrent = status.plan === plan.id && !onTrial;
          const isScheduled = subscription?.scheduled_plan === plan.id;
          let action;
          let badge = isCurrent && <Badge tone="brand">{t("Current plan")}</Badge>;
          if (onTrial && status.plan === plan.id) badge = <Badge tone="brand">{t("Trial")}</Badge>;
          if (isCurrent && subscription?.scheduled_plan) {
            // A switch is booked: offer to stay on the current plan instead.
            action = (
              <PlanButton disabled={!canManage || busy} busy={changing === plan.id} onClick={() => bookChange(plan)}>
                {t("Keep {plan}", { plan: plan.name })}
              </PlanButton>
            );
          } else if (isCurrent) {
            action = <PlanButton disabled current>{t("Current plan")}</PlanButton>;
          } else if (isScheduled) {
            badge = <Badge tone="neutral">{t("From {date}", { date: longDate(subscription.scheduled_change_at, language) })}</Badge>;
            action = <PlanButton disabled current>{t("Starts next period")}</PlanButton>;
          } else if (subscription && plan.id === "free") {
            if (subscription.cancel_at_period_end) {
              // Already cancelled: the workspace moves to Free when the period ends.
              if (periodEnd) badge = <Badge tone="neutral">{t("From {date}", { date: periodEnd })}</Badge>;
              action = <PlanButton disabled current>{t("Starts next period")}</PlanButton>;
            } else {
              // Moving to Free is a cancellation: confirmed here, with what it takes away.
              action = (
                <PlanButton disabled={!canManage || busy} onClick={() => openDialog({ type: "cancel" })}>
                  {t("Cancel subscription")}
                </PlanButton>
              );
            }
          } else if (subscription?.cancel_at_period_end) {
            // Resume the cancelled subscription in the portal before switching.
            action = (
              <PlanButton disabled={!canManage || busy} onClick={openPortal}>{t("Manage in billing portal")}</PlanButton>
            );
          } else if (subscription) {
            action = (
              <PlanButton disabled={!canManage || busy} busy={changing === plan.id} onClick={() => requestChange(plan)}>
                {subscription.current_period_end
                  ? t("Switch to {plan} from {date}", { plan: plan.name, date: longDate(subscription.current_period_end, language) })
                  : t("Switch to {plan} next period", { plan: plan.name })}
              </PlanButton>
            );
          } else if (plan.id === "free") {
            action = <PlanButton disabled>{t("Included")}</PlanButton>;
          } else {
            // EU "button solution": the button itself says the order obliges to
            // pay. The plan is named for screen readers only; its card already
            // shows it to everyone else.
            action = (
              <>
                {canManage && <CheckoutDisclosure planName={plan.name} priceCents={price} legalLang={legalLang} />}
                <PlanButton
                  primary
                  tight={canManage}
                  disabled={!canManage || !consented || busy}
                  busy={redirecting === plan.id}
                  onClick={() => checkout(plan)}
                >
                  {/* One wrapper: the button is a flex row, which drops the space between its children. */}
                  <span>
                    {t("Order with obligation to pay")}{" "}
                    <span className="sr-only">{t("({plan} plan)", { plan: plan.name })}</span>
                  </span>
                </PlanButton>
              </>
            );
          }
          return (
            <PlanCard
              key={plan.id}
              plan={plan}
              price={price}
              isCurrent={isCurrent}
              badge={badge}
              action={action}
            />
          );
        })}
      </div>

      {dialog?.type === "withdraw" && (
        <WithdrawDialog
          lastDay={dialog.window?.last_day}
          planName={planName(dialog.window?.plan)}
          orderedAt={dialog.window?.ordered_at}
          subscriptionLive={dialog.window?.subscription_live !== false}
          onClose={closeDialog}
          onWithdrawn={onWithdrawn}
          onStale={onRefresh}
        />
      )}
      {dialog?.type === "cancel" && (
        <DowngradeDialog
          open
          askReason
          targetPlan="free"
          targetName={planName("free")}
          title={t("Cancel your subscription")}
          description={periodEnd
            ? t("Your plan stays active until {date}, then the workspace moves to Free. The current period is not refunded.", { date: periodEnd })
            : t("Your plan stays active until the end of the paid period, then the workspace moves to Free. The current period is not refunded.")}
          confirmLabel={t("Cancel subscription")}
          keepLabel={t("Keep my plan")}
          busy={dialogBusy}
          error={dialogError}
          onClose={closeDialog}
          onConfirm={confirmCancel}
        />
      )}
      {dialog?.type === "downgrade" && (
        <DowngradeDialog
          open
          targetPlan={dialog.plan.id}
          targetName={dialog.plan.name}
          title={t("Switch to {plan}?", { plan: dialog.plan.name })}
          description={periodEnd
            ? t("{next} starts on {date}. Until then you keep {current}, with nothing extra to pay now.", {
              next: dialog.plan.name,
              date: periodEnd,
              current: planName(subscription.plan),
            })
            : t("{next} starts when your current period ends. Until then you keep {current}.", {
              next: dialog.plan.name,
              current: planName(subscription.plan),
            })}
          confirmLabel={t("Switch to {plan}", { plan: dialog.plan.name })}
          keepLabel={t("Keep my plan")}
          busy={dialogBusy}
          error={dialogError}
          onClose={closeDialog}
          onConfirm={() => confirmDowngrade(dialog.plan)}
        />
      )}
    </>
  );
}


function ReferencePlans() {
  const t = useT();
  return (
    <>
      <Notice icon={FlaskConical} title={t("Local edition: every feature is included")}>
        {t("These are the cloud plans for reference. Nothing here changes this installation.")}
      </Notice>
      <div className="grid gap-6 md:grid-cols-3">
        {PLANS.map((plan) => (
          <PlanCard key={plan.id} plan={plan} price={plan.monthly} isCurrent={false} />
        ))}
      </div>
    </>
  );
}


function checkoutReturn() {
  const params = new URLSearchParams(window.location.search);
  return { outcome: params.get("checkout"), sessionId: params.get("session_id") };
}


// The local edition has no plans (it always resolves to Pro) and no billing or
// /api/test-plans routes, so it renders the catalogue read-only.
export default function Pricing({ planSwitching = true }) {
  const t = useT();
  const queryClient = useQueryClient();
  const [status, setStatus] = useState(null);
  const [testPlan, setTestPlan] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  // Read once per mount: the effect below strips the Stripe return
  // parameters from the URL, and a re-run (React StrictMode) must still see them.
  const [{ outcome, sessionId }] = useState(checkoutReturn);

  useEffect(() => {
    if (!planSwitching) return undefined;
    let active = true;
    if (outcome) {
      // Drop the Stripe return parameters so a reload does not repeat them.
      window.history.replaceState(null, "", window.location.pathname);
    }

    const load = async () => {
      const current = await fetchBillingStatus();
      if (!current.billing_enabled) {
        const selection = await fetchTestPlan();
        if (active) setTestPlan(selection.plan);
      }
      if (outcome === "success" && sessionId && current.billing_enabled) {
        const confirmed = await confirmCheckout(sessionId);
        if (!active) return;
        setStatus(confirmed);
        setMessage(
          confirmed.checkout_status === "complete"
            ? t("Thank you! Your subscription is active.")
            : t("Your payment is being processed. Your plan will switch shortly."),
        );
        queryClient.invalidateQueries({ queryKey: ["plan-capabilities"] });
        queryClient.invalidateQueries({ queryKey: BILLING_STATUS_KEY });
        return;
      }
      if (!active) return;
      setStatus(current);
      if (outcome === "canceled") setMessage(t("Checkout was cancelled. You have not been charged."));
    };

    load().catch(() => {
      if (active) setError(t("Unable to load your plan."));
    });
    return () => {
      active = false;
    };
    // The messages are set once per load; a language change does not reload.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [queryClient, outcome, sessionId, planSwitching]);

  const billing = status?.billing_enabled;

  return (
    <div className="hover-pop-zone mx-auto max-w-5xl space-y-8 animate-fade-up">
      <header className="space-y-2">
        <p className="eyebrow">{t("Portfyl plans")}</p>
        <h1 className="text-2xl font-bold sm:text-3xl">{t("Plans")}</h1>
        <p className="max-w-2xl text-sm text-muted">
          {!planSwitching
            ? t("Compare the Portfyl cloud tiers.")
            : billing
              ? t("Choose the plan that fits how you invest. Prices include VAT.")
              : t("Compare Portfyl tiers and choose which limits and features to test.")}
        </p>
      </header>

      {!planSwitching && <ReferencePlans />}

      <ErrorBanner message={error} />
      {message && (
        <p role="status" className="rounded-2xl border border-hairline bg-surface-card px-5 py-3 text-sm font-medium">
          {message}
        </p>
      )}

      {status && <TrialNotice status={status} />}

      {status && billing && (
        <PaidPlans
          status={status}
          onStatusChange={(next, notice) => {
            setStatus(next);
            queryClient.invalidateQueries({ queryKey: ["plan-capabilities"] });
            queryClient.invalidateQueries({ queryKey: BILLING_STATUS_KEY });
            setMessage(
              notice
              ?? (next.subscription?.scheduled_plan
                ? t("Booked: {plan} starts when your current period ends.", { plan: planName(next.subscription.scheduled_plan) })
                : t("You stay on {plan}.", { plan: planName(next.plan) })),
            );
          }}
          // The dialog shows the outcome itself, so no page message here.
          onWithdrawn={(next) => {
            setStatus(next);
            setMessage("");
            queryClient.invalidateQueries({ queryKey: ["plan-capabilities"] });
            queryClient.invalidateQueries({ queryKey: BILLING_STATUS_KEY });
          }}
          // The server's answer differs from what the page showed: read it again.
          onRefresh={() => {
            queryClient.invalidateQueries({ queryKey: BILLING_STATUS_KEY });
            fetchBillingStatus().then(setStatus).catch(() => {});
          }}
        />
      )}
      {status && !billing && (
        <TestPlans
          currentPlan={testPlan}
          onPlanChanged={(plan) => {
            setTestPlan(plan);
            // The dashboard picks its paid widgets from the plan's capabilities.
            queryClient.invalidateQueries({ queryKey: ["plan-capabilities"] });
            queryClient.invalidateQueries({ queryKey: BILLING_STATUS_KEY });
          }}
        />
      )}

      {/* Terms 2.3 and 9.3: this page states how delayed and how fresh the market
          data is. Keep the numbers equal to the caches (market_data.py: 5 minutes,
          routers/market.py: exchange rates 10 minutes, fundamentals 1 hour). */}
      <p className="financial-meta text-center">
        {t("Market data comes from third parties. Prices are delayed as the exchange delays them (usually up to 15 minutes) and are cached for at most 5 minutes. Exchange rates refresh at most every 10 minutes and fundamentals at most every hour. They are not meant for real-time trading.")}
      </p>
      <p className="financial-meta text-center">
        {t("Variable-cost services remain subject to the displayed fair-use quotas.")}
      </p>
    </div>
  );
}
