import { useRef, useState } from "react";
import { AlertTriangle, LoaderCircle } from "lucide-react";

import { useT } from "../../i18n/I18nProvider";
import { CANCEL_REASONS, COMMENT_MAX_LENGTH } from "../../lib/billingDowngrade";
import { Modal } from "../ui/Modal";
import DowngradePreview, { useDowngradePreview } from "./DowngradePreview";

// The confirm step before a move to a lower plan. It shows what the move takes
// away (/billing/downgrade-preview) and, when `askReason` is set (cancelling a
// subscription), one optional "why" question. `onConfirm({ reason, comment })`
// does the work; the caller owns `busy` and `error` and closes the dialog.
export default function DowngradeDialog({
  open,
  onClose,
  onConfirm,
  targetPlan,
  targetName,
  title,
  description,
  confirmLabel,
  keepLabel,
  askReason = false,
  busy = false,
  error = "",
}) {
  const t = useT();
  const keepRef = useRef(null);
  const [reason, setReason] = useState(null);
  const [comment, setComment] = useState("");
  const preview = useDowngradePreview(targetPlan, open);
  const titleId = "downgrade-dialog-title";
  const descriptionId = "downgrade-dialog-description";

  const confirm = () => {
    const payload = reason
      ? { reason, comment: reason === "other" && comment.trim() ? comment.trim() : undefined }
      : { reason: undefined, comment: undefined };
    onConfirm(payload);
  };

  return (
    <Modal open={open} onClose={busy ? undefined : onClose} titleId={titleId} initialFocusRef={keepRef} className="space-y-4 p-6">
      <div>
        <h2 id={titleId} className="text-lg font-bold">{title}</h2>
        {description && <p id={descriptionId} className="mt-1 text-sm text-muted">{description}</p>}
      </div>

      {error && (
        <p role="alert" className="flex items-start gap-2 rounded-2xl border border-loss bg-surface-card px-4 py-3 text-sm font-medium text-loss">
          <AlertTriangle size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          {error}
        </p>
      )}

      <DowngradePreview query={preview} planName={targetName} />

      {askReason && (
        <fieldset className="space-y-2 border-t border-hairline pt-4">
          <legend className="text-sm font-semibold">{t("Why are you cancelling?")}</legend>
          <p className="text-sm text-muted">{t("Optional. It helps us improve Portfyl, and you can skip it.")}</p>
          <div className="space-y-1">
            {CANCEL_REASONS.map(([code, label]) => (
              <label key={code} className="flex min-h-11 cursor-pointer items-center gap-3 text-sm">
                <input
                  type="radio"
                  name="cancel-reason"
                  value={code}
                  checked={reason === code}
                  onChange={() => setReason(code)}
                  disabled={busy}
                  className="h-4 w-4 accent-brand"
                />
                {t(label)}
              </label>
            ))}
          </div>
          {reason === "other" && (
            <label className="block text-sm text-muted">
              {t("Tell us more (optional)")}
              <textarea
                value={comment}
                onChange={(event) => setComment(event.target.value)}
                maxLength={COMMENT_MAX_LENGTH}
                rows={3}
                disabled={busy}
                className="input mt-1.5"
              />
            </label>
          )}
        </fieldset>
      )}

      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <button
          ref={keepRef}
          type="button"
          onClick={onClose}
          disabled={busy}
          className="btn-ghost flex min-h-11 items-center justify-center text-sm font-semibold disabled:opacity-60"
        >
          {keepLabel}
        </button>
        <button
          type="button"
          onClick={confirm}
          disabled={busy}
          className="btn-primary flex min-h-11 items-center justify-center gap-2 text-sm font-semibold disabled:opacity-60"
        >
          {busy && <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />}
          {askReason && !reason ? t("Skip and cancel subscription") : confirmLabel}
        </button>
      </div>
    </Modal>
  );
}
