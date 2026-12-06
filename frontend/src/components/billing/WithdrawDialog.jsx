import { useEffect, useRef, useState } from "react";
import { AlertTriangle, LoaderCircle } from "lucide-react";

import { withdrawFromContract } from "../../api";
import { useI18n } from "../../i18n/I18nProvider";
import { billingErrorCode, longDate } from "../../lib/billingFormat";
import { formatMoney } from "../../lib/format";
import { Modal } from "../ui/Modal";

// Right of withdrawal, within 14 days of the first paid order (the server
// decides whether it is still open). Confirming cancels the subscription on
// the spot and refunds the full amount; the workspace stays and falls to Free.
//   onWithdrawn(status)  the billing status after a successful withdrawal
//   onStale()            the server says the window closed or there is nothing
//                        to withdraw from: re-read the billing status
export default function WithdrawDialog({ onClose, onWithdrawn, onStale, endsAt }) {
  const { t, language } = useI18n();
  // One ref for the dialog's first button: "Keep my subscription" while asking,
  // "Close" once there is an outcome.
  const focusRef = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [closed, setClosed] = useState(false);
  const [outcome, setOutcome] = useState(null);
  const titleId = "withdraw-dialog-title";
  const deadline = longDate(endsAt, language);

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

  const withdraw = async () => {
    setBusy(true);
    setError("");
    try {
      const result = await withdrawFromContract(language);
      const refund = result?.withdrawal;
      const cents = refund?.amount_cents;
      const currency = typeof refund?.currency === "string" && refund.currency ? refund.currency : null;
      setOutcome({
        refunded: refund?.refunded === true,
        amount: typeof cents === "number" && Number.isFinite(cents) && currency
          ? formatMoney(cents / 100, currency)
          : null,
      });
      onWithdrawn(result);
    } catch (err) {
      const code = billingErrorCode(err);
      if (err?.response?.status === 409 && code === "withdrawal_window_closed") {
        setClosed(true);
        setError(t("The 14-day withdrawal period has ended, so no refund applies. Your subscription is unchanged."));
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

  return (
    <Modal open onClose={busy ? undefined : onClose} titleId={titleId} initialFocusRef={focusRef} className="space-y-4 p-6">
      <h2 id={titleId} className="text-lg font-bold">
        {done ? t("Subscription withdrawn") : t("Withdraw from contract")}
      </h2>

      {error && (
        <p role="alert" className="flex items-start gap-2 rounded-2xl border border-loss bg-surface-card px-4 py-3 text-sm font-medium text-loss">
          <AlertTriangle size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          {error}
        </p>
      )}

      {done ? (
        <p role="status" className="text-sm text-muted">
          {outcome.refunded
            ? (outcome.amount
              ? t("We cancelled your subscription and refunded {amount}. The money returns to your original payment method; the payment provider will e-mail you a confirmation. Your workspace stays and is now on the Free plan.", { amount: outcome.amount })
              : t("We cancelled your subscription and refunded your payment. The money returns to your original payment method; the payment provider will e-mail you a confirmation. Your workspace stays and is now on the Free plan."))
            : t("We cancelled your subscription. Your workspace stays and is now on the Free plan.")}
        </p>
      ) : !closed && (
        <div className="space-y-3 text-sm">
          <ul className="list-disc space-y-1.5 pl-5 text-ink">
            <li>{t("Your subscription is cancelled immediately.")}</li>
            <li>{t("The full amount you paid is refunded to your original payment method.")}</li>
            <li>{t("Your workspace and data stay. The workspace moves to the Free plan right away.")}</li>
          </ul>
          {deadline && (
            <p className="text-muted">{t("You can withdraw until {date}.", { date: deadline })}</p>
          )}
        </div>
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
              {t("Keep my subscription")}
            </button>
            <button
              type="button"
              onClick={withdraw}
              disabled={busy}
              className="btn-primary flex min-h-11 items-center justify-center gap-2 text-sm font-semibold disabled:opacity-60"
            >
              {busy && <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />}
              {t("Withdraw and get a refund")}
            </button>
          </>
        )}
      </div>
    </Modal>
  );
}
