import { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { AlertTriangle, LoaderCircle, X } from "lucide-react";

import { openBillingPortal } from "../../api";
import { useAuth } from "../../auth/AuthProvider";
import { useI18n } from "../../i18n/I18nProvider";
import { billingStatusQuery } from "../../lib/billingStatusQuery";
import { longDate } from "../../lib/billingFormat";
import { Badge } from "../ui/Badge";

const hiddenKey = (workspaceId) => `portfyl.pastDueHidden.${workspaceId}`;

// Hiding lasts for this browser session only (sessionStorage): a failed
// payment is not something to silence for good.
function readHidden(workspaceId) {
  try {
    return window.sessionStorage.getItem(hiddenKey(workspaceId)) === "1";
  } catch {
    return false;
  }
}

function writeHidden(workspaceId) {
  try {
    window.sessionStorage.setItem(hiddenKey(workspaceId), "1");
  } catch {
    // Storage blocked: the banner is simply hidden until the next render.
  }
}

// Cloud only (mounted by the cloud edition's shell). Shown while the
// subscription is past due, with the way to fix it: the owner opens the
// billing portal to update the payment method, anyone else is told who can.
export default function PastDueBanner() {
  const { t, language } = useI18n();
  const workspaceId = useAuth().currentWorkspace?.id;
  const { data: status } = useQuery(billingStatusQuery);
  const [hidden, setHidden] = useState(() => readHidden(workspaceId));
  const portal = useMutation({
    mutationFn: openBillingPortal,
    onSuccess: ({ url }) => window.location.assign(url),
  });

  useEffect(() => {
    setHidden(readHidden(workspaceId));
  }, [workspaceId]);

  // `past_due` is the server's own boolean on the billing status; an absent
  // field counts as false. The subscription's status stays a second source.
  const subscription = status?.subscription;
  const pastDue = status?.past_due === true || subscription?.status === "past_due";
  if (!pastDue || hidden) return null;

  const deadline = longDate(subscription?.grace_ends_at, language);
  const canManage = status.can_manage_billing === true;
  let message;
  if (canManage) {
    message = deadline
      ? t("Your last payment failed. Update your payment method by {date} to keep your plan.", { date: deadline })
      : t("Your last payment failed. Update your payment method to keep your plan.");
  } else {
    message = deadline
      ? t("Your last payment failed. The workspace owner needs to update the payment method by {date} to keep the plan.", { date: deadline })
      : t("Your last payment failed. The workspace owner needs to update the payment method to keep the plan.");
  }

  const hide = () => {
    writeHidden(workspaceId);
    setHidden(true);
  };

  return (
    <div role="status" className="card mb-4 flex flex-wrap items-center justify-between gap-x-4 gap-y-3 animate-fade-up sm:mb-6">
      <div className="flex min-w-0 flex-wrap items-center gap-3">
        <AlertTriangle size={16} aria-hidden="true" className="shrink-0 text-loss" />
        <Badge tone="loss">{t("Payment failed")}</Badge>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-ink">{message}</p>
          {portal.isError && (
            <p role="alert" className="mt-1 text-sm font-medium text-loss">
              {t("The payment page could not be opened. Please try again.")}
            </p>
          )}
        </div>
      </div>
      <div className="flex items-center gap-2">
        {canManage && (
          <button
            type="button"
            onClick={() => portal.mutate()}
            disabled={portal.isPending}
            className="btn-primary inline-flex min-h-11 items-center gap-2 text-sm disabled:opacity-60"
          >
            {portal.isPending && <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />}
            {t("Update payment method")}
          </button>
        )}
        <button
          type="button"
          onClick={hide}
          aria-label={t("Hide payment notice for now")}
          className="btn-ghost grid h-11 w-11 shrink-0 place-items-center rounded-full"
        >
          <X size={16} aria-hidden="true" />
        </button>
      </div>
    </div>
  );
}
