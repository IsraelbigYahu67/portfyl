import { useEffect, useRef, useState } from "react";
import { AlertTriangle, LoaderCircle } from "lucide-react";

import { withdrawFromContract } from "../../api";
import { useAuth } from "../../auth/AuthProvider";
import { useI18n } from "../../i18n/I18nProvider";
import { billingErrorCode } from "../../lib/billingFormat";
import { formatMoney } from "../../lib/format";
import { FormField } from "../auth/FormField";
import { Modal } from "../ui/Modal";
import WithdrawalAmounts from "./WithdrawalAmounts";
import { previewReady, useWithdrawalPreview } from "./useWithdrawalPreview";
import { calendarDayText, receivedAtText, withdrawalDate } from "./withdrawalFormat";

// Right of withdrawal, within 14 days of the first paid order (the server
// decides whether it is still open). It is the withdrawal form of section 1830a
// of the Civil Code: the person's name, which contract it is (read-only) and
// the e-mail for the confirmation, then a second, separate confirming button.
// Confirming cancels the subscription on the spot (when it is still running)
// and refunds the full amount paid; the amount comes from the server and must
// be on screen before the person can confirm. The workspace stays and falls to Free. The dialog title is the entry
// button's label and the confirming button reads "Confirm withdrawal from the
// contract" (Directive 2011/83, Art. 11a).
//   planName, orderedAt  identify the contract (plan and order date), read-only
//   lastDay              "YYYY-MM-DD", the last day of the period (Czech calendar)
//   subscriptionLive     false when the subscription has already ended: nothing
//                        is cancelled or moved to Free by the withdrawal
//   onWithdrawn(status)  the billing status after a successful withdrawal
//   onStale()            the server says the window closed, the contract was
//                        already withdrawn, or there is nothing to withdraw
//                        from: re-read the billing status
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function WithdrawDialog({ onClose, onWithdrawn, onStale, lastDay, planName, orderedAt, subscriptionLive = true }) {
  const { t, language } = useI18n();
  const { user } = useAuth();
  // One ref for the dialog's first button: "Keep my subscription" (or "Close"
  // when there is no live subscription to keep) while asking, "Close" once
  // there is an outcome.
  const focusRef = useRef(null);
  const [fullName, setFullName] = useState(user?.display_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [emailError, setEmailError] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [closed, setClosed] = useState(false);
  const [outcome, setOutcome] = useState(null);
  const titleId = "withdraw-dialog-title";
  const preview = useWithdrawalPreview(true);
  const amountsShown = previewReady(preview);
  const deadline = calendarDayText(lastDay, language);
  const ordered = withdrawalDate(orderedAt, language);

  const failureMessage = (err) => {
    const code = billingErrorCode(err);
    const status = err?.response?.status;
    if (code === "workspace_owner_required") return t("Only the workspace owner can withdraw from the contract.");
    if (code === "payment_provider_unavailable" || status === 502) {
      return t("The payment provider is not reachable right now. Nothing was changed. Please try again in a moment.");
    }
    if (code === "subscription_refund_failed" || code === "subscription_cancel_failed" || status === 503) {
      return t("We could not complete the withdrawal. Nothing was changed, so you can safely try again in a moment.");
    }
    return t("The withdrawal could not be completed. Nothing was changed. Please try again.");
  };

  const withdraw = async (event) => {
    event.preventDefault();
    if (!amountsShown) return;
    const contactEmail = email.trim();
    if (contactEmail && !EMAIL_PATTERN.test(contactEmail)) {
      setEmailError(t("Enter a valid e-mail address for the confirmation."));
      return;
    }
    setEmailError("");
    setBusy(true);
    setError("");
    try {
      const result = await withdrawFromContract(language, { fullName, contactEmail });
      const refund = result?.withdrawal;
      const cents = refund?.amount_cents;
      const currency = typeof refund?.currency === "string" && refund.currency ? refund.currency : null;
      setOutcome({
        // Read now: the status refresh after the withdrawal flips the prop.
        wasLive: subscriptionLive,
        refunded: refund?.refunded === true,
        amount: typeof cents === "number" && Number.isFinite(cents) && currency
          ? formatMoney(cents / 100, currency)
          : null,
        receivedAt: receivedAtText(refund?.received_at, language),
        email: contactEmail,
        confirmationSent: refund?.confirmation_sent !== false,
      });
      onWithdrawn(result);
    } catch (err) {
      const code = billingErrorCode(err);
      if (err?.response?.status === 409 && code === "withdrawal_window_closed") {
        setClosed(true);
        setError(t("The 14-day withdrawal period has ended, so no refund applies. Your subscription is unchanged."));
        onStale();
      } else if (err?.response?.status === 409 && code === "withdrawal_already_done") {
        setClosed(true);
        setError(t("You have already withdrawn from this contract."));
        onStale();
      } else if (err?.response?.status === 409 && code === "no_active_subscription") {
        setClosed(true);
        setError(t("There is no active subscription to withdraw from."));
        onStale();
      } else {
        setError(failureMessage(err));
      }
    } finally {
      setBusy(false);
    }
  };

  const done = outcome !== null;
  const finished = done || closed;

  // The button that had focus is replaced by the outcome's Close button.
  useEffect(() => {
    if (finished) focusRef.current?.focus();
  }, [finished]);

  const contract = (() => {
    if (!planName) return null;
    return ordered
      ? t("{plan} plan, ordered on {date}", { plan: planName, date: ordered })
      : t("{plan} plan", { plan: planName });
  })();

  return (
    <Modal open onClose={busy ? undefined : onClose} titleId={titleId} initialFocusRef={focusRef} className="space-y-4 p-6">
      <h2 id={titleId} className="text-lg font-bold">
        {done ? t("Subscription withdrawn") : t("Withdraw from the contract here")}
      </h2>

      {error && (
        <p role="alert" className="flex items-start gap-2 rounded-2xl border border-loss bg-surface-card px-4 py-3 text-sm font-medium text-loss">
          <AlertTriangle size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          {error}
        </p>
      )}

      {done ? (
        <div role="status" className="space-y-2 text-sm text-muted">
          <p className="font-semibold text-ink">
            {outcome.receivedAt
              ? t("Your withdrawal was received on {datetime}.", { datetime: outcome.receivedAt })
              : t("Your withdrawal was received.")}
          </p>
          {outcome.confirmationSent && (
            <p>
              {outcome.email
                ? t("We have sent a confirmation of your withdrawal to {email}.", { email: outcome.email })
                : t("We have sent a confirmation of your withdrawal by e-mail.")}
            </p>
          )}
          <p>
            {outcome.wasLive
              ? (outcome.refunded
                ? (outcome.amount
                  ? t("We cancelled your subscription and refunded {amount}. The money returns to your original payment method; the payment provider will e-mail you a confirmation. Your workspace stays and is now on the Free plan.", { amount: outcome.amount })
                  : t("We cancelled your subscription and refunded your payment. The money returns to your original payment method; the payment provider will e-mail you a confirmation. Your workspace stays and is now on the Free plan."))
                : t("We cancelled your subscription. Your workspace stays and is now on the Free plan."))
              // The subscription had already ended: nothing was cancelled and
              // the plan did not change, so only the refund is reported.
              : (outcome.refunded
                ? (outcome.amount
                  ? t("We refunded {amount}. The money returns to your original payment method; the payment provider will e-mail you a confirmation. Your workspace stays.", { amount: outcome.amount })
                  : t("We refunded your payment. The money returns to your original payment method; the payment provider will e-mail you a confirmation. Your workspace stays."))
                : t("Your workspace and data stay."))}
          </p>
        </div>
      ) : !closed && (
        <form id="withdraw-form" onSubmit={withdraw} noValidate className="space-y-4 text-sm">
          <ul className="list-disc space-y-1.5 pl-5 text-ink">
            {subscriptionLive && <li>{t("Your subscription is cancelled immediately.")}</li>}
            <li>{t("We refund the full amount you paid. The refund goes to your original payment method.")}</li>
            <li>
              {subscriptionLive
                ? t("Your workspace and data stay. The workspace moves to the Free plan right away.")
                : t("Your workspace and data stay.")}
            </li>
          </ul>
          <WithdrawalAmounts query={preview} />
          {deadline && (
            <p className="text-muted">{t("You can withdraw until {date}.", { date: deadline })}</p>
          )}

          <FormField
            label={t("Your name")}
            name="full_name"
            autoComplete="name"
            maxLength={200}
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            disabled={busy}
          />
          {contract && (
            <div className="space-y-1.5">
              <p className="eyebrow">{t("Contract")}</p>
              <p className="rounded-2xl border border-hairline bg-surface-card-elevated px-4 py-3 font-medium">{contract}</p>
            </div>
          )}
          <FormField
            label={t("E-mail for the confirmation")}
            name="contact_email"
            type="email"
            autoComplete="email"
            maxLength={254}
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              setEmailError("");
            }}
            error={emailError}
            disabled={busy}
          />
        </form>
      )}

      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        {finished ? (
          <button
            ref={focusRef}
            type="button"
            onClick={onClose}
            className="btn-primary flex min-h-11 items-center justify-center text-sm font-semibold"
          >
            {t("Close")}
          </button>
        ) : (
          <>
            <button
              ref={focusRef}
              type="button"
              onClick={onClose}
              disabled={busy}
              className="btn-ghost flex min-h-11 items-center justify-center text-sm font-semibold disabled:opacity-60"
            >
              {subscriptionLive ? t("Keep my subscription") : t("Close")}
            </button>
            <button
              type="submit"
              form="withdraw-form"
              disabled={busy || !amountsShown}
              className="btn-primary flex min-h-11 items-center justify-center gap-2 text-sm font-semibold disabled:opacity-60"
            >
              {busy && <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />}
              {t("Confirm withdrawal from the contract")}
            </button>
          </>
        )}
      </div>
    </Modal>
  );
}
