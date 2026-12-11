import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, Loader2, Lock } from "lucide-react";

import { fetchEmailPreferences, updateEmailPreferences } from "../../api";
import { useT } from "../../i18n/I18nProvider";
import { AsyncSection, Skeleton } from "../ui";
import Toggle from "../ui/Toggle";

// Contract (backend/routers/settings.py, roadmap W10 item 182):
//   GET /settings/email-preferences -> { lifecycle_emails: bool, product_updates: bool }
//   PUT /settings/email-preferences  (the same two bools, both required) -> the saved pair
// Both are opt-in: they are off until the user turns them on. Billing, security
// and account e-mails are mandatory, so they are only listed, never switchable.
const PREFERENCES_KEY = ["settings", "email-preferences"];
const OFF = { lifecycle_emails: false, product_updates: false };

function PreferenceRow({ id, label, description, checked, disabled, onChange }) {
  return (
    // A <label> around the switch: a click anywhere on the row (the text too)
    // presses the switch, and a click on the switch itself still counts once.
    <label
      className={`flex items-center justify-between gap-4 rounded-lg p-3 transition-colors duration-200 hover:bg-surface-hover ${
        disabled ? "cursor-default" : "cursor-pointer"
      }`}
    >
      <div className="min-w-0">
        <p id={`${id}-label`} className="text-sm font-medium text-ink">{label}</p>
        <p id={`${id}-desc`} className="mt-0.5 text-xs text-muted">{description}</p>
      </div>
      {/* The switch itself is a 36 x 20 px control: the wrapper gives it a touch target. */}
      <span className="flex min-h-11 min-w-11 shrink-0 items-center justify-end md:min-h-0 md:min-w-0">
        <Toggle checked={checked} disabled={disabled} onChange={onChange} aria-label={label} />
      </span>
    </label>
  );
}

function PreferencesSkeleton() {
  return (
    <div className="space-y-4" aria-hidden="true">
      {[0, 1].map((row) => (
        <div key={row} className="flex items-center gap-3">
          <div className="flex-1 space-y-2">
            <Skeleton h="0.9rem" w="40%" />
            <Skeleton h="0.75rem" w="70%" />
          </div>
          <Skeleton w="2.25rem" h="1.25rem" rounded="999px" />
        </div>
      ))}
    </div>
  );
}

export default function EmailNotificationsCard() {
  const t = useT();
  const queryClient = useQueryClient();
  const [saved, setSaved] = useState(false);
  // Bumped on every successful save so the "Saved." line replays its animation.
  const [saveCount, setSaveCount] = useState(0);
  const [saveError, setSaveError] = useState(false);

  const query = useQuery({ queryKey: PREFERENCES_KEY, queryFn: fetchEmailPreferences, retry: false });

  const save = useMutation({
    mutationFn: (body) => updateEmailPreferences(body),
    onMutate: () => { setSaved(false); setSaveError(false); },
    onSuccess: (data) => {
      queryClient.setQueryData(PREFERENCES_KEY, {
        lifecycle_emails: Boolean(data?.lifecycle_emails),
        product_updates: Boolean(data?.product_updates),
      });
      setSaved(true);
      setSaveCount((n) => n + 1);
    },
    // The switch was never changed in the cache, so it falls back by itself.
    onError: () => setSaveError(true),
  });

  const stored = query.data ?? OFF;
  // While a save is in flight the switch shows the value being saved.
  const shown = save.isPending ? save.variables : stored;
  const change = (key) => (value) => save.mutate({
    lifecycle_emails: stored.lifecycle_emails,
    product_updates: stored.product_updates,
    [key]: value,
  });

  return (
    <div className="space-y-5 rounded-xl border border-surface-border bg-surface-card p-6">
      <div>
        <h3 id="settings-email-notifications-heading" className="text-lg font-semibold">{t("E-mail notifications")}</h3>
        <p className="mt-0.5 text-sm text-muted">
          {t("Choose which optional e-mails Portfyl may send you. Both are off until you turn them on.")}
        </p>
      </div>

      <AsyncSection
        isLoading={query.isLoading}
        error={query.data ? null : query.error}
        onRetry={() => query.refetch()}
        loading={<PreferencesSkeleton />}
      >
        <div className="space-y-1">
          <PreferenceRow
            id="email-pref-lifecycle"
            label={t("Getting-started tips and reminders")}
            description={t("Short e-mails that help you set up Portfyl and come back to it, for example while your portfolio is still empty.")}
            checked={shown.lifecycle_emails}
            disabled={save.isPending}
            onChange={change("lifecycle_emails")}
          />
          <PreferenceRow
            id="email-pref-updates"
            label={t("Product updates")}
            description={t("News about new features and improvements.")}
            checked={shown.product_updates}
            disabled={save.isPending}
            onChange={change("product_updates")}
          />
        </div>
      </AsyncSection>

      {saveError && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-loss/30 bg-loss/10 px-4 py-3 text-sm text-loss">
          <AlertCircle size={16} className="shrink-0" aria-hidden="true" />
          {t("We couldn't save your e-mail settings. Please try again.")}
        </div>
      )}
      {/* Always in the page, so a screen reader announces the change. */}
      <div role="status" aria-live="polite">
        {save.isPending && (
          <p className="flex items-center gap-2 text-sm text-muted">
            <Loader2 size={16} className="animate-spin" aria-hidden="true" />{t("Saving…")}
          </p>
        )}
        {saved && !save.isPending && (
          <p key={saveCount} className="flex animate-fade-up items-center gap-2 text-sm text-gain">
            <CheckCircle2 size={16} className="shrink-0" aria-hidden="true" />{t("Saved.")}
          </p>
        )}
      </div>

      <div className="border-t border-surface-border pt-4">
        <h4 id="email-always-sent-heading" className="flex items-center gap-2 text-sm font-semibold text-ink">
          <Lock size={14} className="shrink-0 text-muted" aria-hidden="true" />{t("Always sent")}
        </h4>
        <p className="mt-0.5 text-xs text-muted">
          {t("These e-mails are needed to run your account, so they can't be switched off.")}
        </p>
        <ul aria-labelledby="email-always-sent-heading" className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
          <li>{t("Security notices, such as password and e-mail changes")}</li>
          <li>{t("Billing and subscription notices")}</li>
          <li>{t("Account notices, such as verification and deletion confirmations")}</li>
        </ul>
      </div>
    </div>
  );
}
