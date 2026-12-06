import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, LoaderCircle } from "lucide-react";

import { fetchDowngradePreview } from "../../api";
import { useT } from "../../i18n/I18nProvider";
import { CAPABILITY_LABELS, RESOURCE_LABELS } from "../../lib/billingDowngrade";

// Always read fresh and never cached: the answer depends on what the workspace
// holds right now, and a stale "nothing is lost" would mislead.
export function useDowngradePreview(plan, enabled = true) {
  return useQuery({
    queryKey: ["downgrade-preview", plan],
    queryFn: () => fetchDowngradePreview(plan),
    enabled: enabled && Boolean(plan),
    staleTime: 0,
    gcTime: 0,
    retry: false,
  });
}

function capabilityLabel(key, t) {
  const label = CAPABILITY_LABELS[key];
  return label ? t(label) : key.replace(/_/g, " ");
}

function resourceLabel(key, t) {
  const label = RESOURCE_LABELS[key];
  return label ? t(label) : key.replace(/_/g, " ");
}

// What a move to a lower plan takes away: the features that become unavailable
// and the items that stay visible but turn read-only. `query` is the result of
// useDowngradePreview; `planName` is the target plan's display name.
export default function DowngradePreview({ query, planName }) {
  const t = useT();

  if (query.isPending || (query.isFetching && !query.data)) {
    return (
      <p role="status" className="flex items-center gap-2 text-sm text-muted">
        <LoaderCircle size={16} className="animate-spin" aria-hidden="true" />
        {t("Checking what changes…")}
      </p>
    );
  }

  if (query.isError) {
    return (
      <div role="alert" className="flex flex-col gap-2 rounded-2xl border border-hairline bg-surface-card-elevated px-4 py-3 text-sm">
        <span className="flex items-start gap-2 font-medium text-ink">
          <AlertTriangle size={16} className="mt-0.5 shrink-0 text-loss" aria-hidden="true" />
          {t("We could not check what changes with this plan. You can still continue.")}
        </span>
        <button
          type="button"
          onClick={() => query.refetch()}
          className="btn-ghost flex min-h-11 items-center justify-center self-start text-sm font-semibold"
        >
          {t("Try again")}
        </button>
      </div>
    );
  }

  const lost = query.data?.lost_capabilities ?? [];
  const readOnly = query.data?.read_only ?? [];

  return (
    <div className="space-y-4 text-sm">
      {lost.length > 0 && (
        <section aria-labelledby="downgrade-lost-title">
          <h3 id="downgrade-lost-title" className="font-semibold text-ink">
            {t("No longer available on {plan}", { plan: planName })}
          </h3>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-muted">
            {lost.map((key) => <li key={key}>{capabilityLabel(key, t)}</li>)}
          </ul>
        </section>
      )}

      {readOnly.length > 0 ? (
        <section aria-labelledby="downgrade-readonly-title">
          <h3 id="downgrade-readonly-title" className="font-semibold text-ink">
            {t("Becomes read-only")}
          </h3>
          <ul className="mt-1.5 space-y-1 text-muted">
            {readOnly.map((item) => (
              <li key={item.resource} className="flex flex-wrap items-baseline justify-between gap-x-4">
                <span className="text-ink">{resourceLabel(item.resource, t)}</span>
                <span className="tnum">
                  {t("In use: {used}, allowed: {limit}, read-only: {count}", {
                    used: item.used,
                    limit: item.limit,
                    count: item.read_only_count,
                  })}
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-muted">
            {t("Read-only items stay visible and you can still delete them, but you can no longer edit or sync them. Your oldest items within the limit stay editable.")}
          </p>
        </section>
      ) : (
        <p className="text-muted">{t("Nothing in your workspace becomes read-only.")}</p>
      )}
    </div>
  );
}
