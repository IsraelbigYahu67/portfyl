import { useEffect, useId, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, Copy } from "lucide-react";
import { EDITION_REFERRALS } from "@edition-manifest";

import { fetchReferralInfo } from "../../api";
import { useOptionalAnalytics } from "../../analytics/AnalyticsProvider";
import { ANALYTICS_EVENTS } from "../../analytics/eventContract";
import { useT } from "../../i18n/I18nProvider";

const DEFAULT_LIMIT_PER_YEAR = 12;
const COPIED_MESSAGE_MS = 4000;

// Clipboard API first; the old select-and-copy for browsers or pages without it.
async function copyText(text, input) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    /* Fall through to the fallback below. */
  }
  try {
    input?.focus();
    input?.select();
    return Boolean(document.execCommand?.("copy"));
  } catch {
    return false;
  }
}

function ReferralCardContent({ info }) {
  const t = useT();
  const analytics = useOptionalAnalytics();
  const inputId = useId();
  const inputRef = useRef(null);
  const timer = useRef(null);
  // "copied" | "failed" | null. Read out through the live region below.
  const [copyState, setCopyState] = useState(null);

  useEffect(() => () => clearTimeout(timer.current), []);

  const counts = info.counts ?? {};
  const joined = Number(counts.joined) || 0;
  const rewarded = Number(counts.rewarded) || 0;
  const limit = Number(info.limit_per_year) || DEFAULT_LIMIT_PER_YEAR;

  async function handleCopy() {
    const ok = await copyText(info.link, inputRef.current);
    setCopyState(ok ? "copied" : "failed");
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setCopyState(null), COPIED_MESSAGE_MS);
    // Only the fact that it was copied: never the code or the link.
    if (ok) analytics?.capture(ANALYTICS_EVENTS.REFERRAL_LINK_COPIED, {});
  }

  return (
    <div className="rounded-xl border border-surface-border bg-surface-card p-6 space-y-4">
      <div>
        <h3 className="text-lg font-semibold">{t("Recommend Portfyl")}</h3>
        <p className="mt-0.5 text-sm text-muted">
          {t("Share your personal link. Once a friend you recommend pays their first invoice, you get a month of Pro.")}
        </p>
      </div>

      <div>
        <label htmlFor={inputId} className="mb-1.5 block text-sm font-semibold">{t("Your personal link")}</label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            id={inputId}
            ref={inputRef}
            type="text"
            readOnly
            value={info.link}
            onFocus={(event) => event.target.select()}
            className="input min-h-11 md:min-h-0 text-base md:text-sm"
          />
          <button
            type="button"
            onClick={handleCopy}
            className="btn-ghost inline-flex shrink-0 items-center justify-center gap-2 min-h-11 md:min-h-0 text-sm font-medium"
          >
            {copyState === "copied" ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}
            {t("Copy link")}
          </button>
        </div>
        {/* Always in the page so a screen reader announces the change. */}
        <p role="status" aria-live="polite" className="mt-1.5 min-h-4 text-xs text-muted">
          {copyState === "copied" && t("Copied")}
          {copyState === "failed" && t("Couldn't copy the link. Select it and copy it yourself.")}
        </p>
      </div>

      <ul className="space-y-1 text-sm text-ink">
        <li>{t("Friends who joined: {count}", { count: joined })}</li>
        <li>{t("Rewards received: {count}", { count: rewarded })}</li>
      </ul>

      <p className="text-xs text-muted">
        {t("You only see counts, never who joined.")}{" "}
        {t("You can earn up to {limit} rewards per year.", { limit })}
      </p>
    </div>
  );
}

// Fetched only in the cloud edition. Nothing is drawn while loading, when the
// programme is switched off (`enabled: false`) or when the request fails: no
// empty card and no error message for a feature that may simply not exist yet.
function CloudReferralCard() {
  const { data } = useQuery({
    queryKey: ["referrals", "me"],
    queryFn: fetchReferralInfo,
    retry: false,
    staleTime: 60_000,
    refetchOnWindowFocus: false,
  });
  if (data?.enabled !== true || typeof data.link !== "string" || !data.link) return null;
  return <ReferralCardContent info={data} />;
}

export default function ReferralCard() {
  return EDITION_REFERRALS ? <CloudReferralCard /> : null;
}
