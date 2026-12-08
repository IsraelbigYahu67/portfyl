import { AlertTriangle, LoaderCircle } from "lucide-react";

import { useI18n } from "../../i18n/I18nProvider";
import { formatMoney } from "../../lib/format";

// The refunded amount of a withdrawal (the full amount paid), as the server
// computed it (billing/withdrawal-preview). Shown by the withdrawal dialog
// and by the deletion dialog inside the 14 days, which stay unconfirmable until
// this is on screen.
//   query  the useWithdrawalPreview() result
export default function WithdrawalAmounts({ query }) {
  const { t } = useI18n();

  if (query.isError) {
    return (
      <div role="alert" className="flex flex-col gap-2 rounded-2xl border border-loss bg-surface-card px-4 py-3 text-sm font-medium text-loss">
        <span className="flex items-start gap-2">
          <AlertTriangle size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          {t("We could not calculate your refund, so you cannot confirm yet. Please try again.")}
        </span>
        <button
          type="button"
          onClick={() => query.refetch()}
          className="btn-ghost flex min-h-11 items-center justify-center self-start text-sm font-medium md:min-h-0"
        >
          {t("Try again")}
        </button>
      </div>
    );
  }

  if (!query.data || query.isFetching) {
    return (
      <p role="status" className="flex items-center gap-2 text-sm text-muted">
        <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />
        {t("Calculating your refund…")}
      </p>
    );
  }

  const { refund_cents: refundCents, currency } = query.data;
  const known = Number.isFinite(refundCents) && typeof currency === "string" && currency;
  if (!known) {
    return <p className="text-sm font-medium text-ink">{t("Nothing was paid for this subscription, so there is nothing to refund.")}</p>;
  }
  return (
    <p className="text-sm font-semibold text-ink" role="note">
      {t("We refund you the full amount you paid: {refund}.", { refund: formatMoney(refundCents / 100, currency) })}
    </p>
  );
}
