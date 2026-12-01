import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, Loader2, LogOut, Monitor } from "lucide-react";

import { api } from "../../api";
import { useAuth } from "../../auth/AuthProvider";
import { useI18n } from "../../i18n/I18nProvider";
import { AsyncSection, Skeleton } from "../ui";
import { Badge } from "../ui/Badge";

// Contract (backend/routers/auth.py, session-security plan Task 2):
//   GET    /auth/sessions              -> { sessions: [{ id, browser, os, country, created_at, last_seen_at, current }] }
//   DELETE /auth/sessions/{id}         -> 204, or 404 { code: "session_not_found" } once it is gone
//   POST   /auth/sessions/revoke-others -> { revoked: <int> }
const SESSIONS_KEY = ["auth", "sessions"];

const fetchSessions = () => api.get("/auth/sessions").then((response) => response.data?.sessions ?? []);
const revokeSession = (id) => api.delete(`/auth/sessions/${encodeURIComponent(id)}`);
const revokeOtherSessions = () => api.post("/auth/sessions/revoke-others").then((response) => response.data);

const isKnown = (value) => typeof value === "string" && value.trim() !== "" && value.trim().toLowerCase() !== "unknown";

function deviceLabel(session, t) {
  const browser = isKnown(session.browser) ? session.browser.trim() : null;
  const os = isKnown(session.os) ? session.os.trim() : null;
  if (browser && os) return t("{browser} on {os}", { browser, os });
  return browser ?? os ?? t("Unknown device");
}

function countryName(code, language, t) {
  if (!code) return t("Unknown location");
  try {
    return new Intl.DisplayNames([language], { type: "region" }).of(code) ?? code;
  } catch {
    return code;
  }
}

const MINUTE = 60;
const HOUR = 3600;
const DAY = 86400;

// "3 hours ago" / "yesterday" in the app's language; the full date is the tooltip.
function relativeTime(iso, language, now = Date.now()) {
  const when = new Date(iso).getTime();
  if (!Number.isFinite(when)) return null;
  const seconds = Math.min(0, Math.round((when - now) / 1000));
  const abs = -seconds;
  let value;
  let unit;
  if (abs < MINUTE) [value, unit] = [0, "second"];
  else if (abs < HOUR) [value, unit] = [-Math.floor(abs / MINUTE), "minute"];
  else if (abs < DAY) [value, unit] = [-Math.floor(abs / HOUR), "hour"];
  else if (abs < 60 * DAY) [value, unit] = [-Math.floor(abs / DAY), "day"];
  else [value, unit] = [-Math.floor(abs / (30 * DAY)), "month"];
  try {
    return new Intl.RelativeTimeFormat([language], { numeric: "auto" }).format(value, unit);
  } catch {
    return null;
  }
}

function fullDate(iso, language) {
  try {
    return new Intl.DateTimeFormat([language], { dateStyle: "medium", timeStyle: "short" }).format(new Date(iso));
  } catch {
    return iso;
  }
}

function SessionRow({ session, language, busy, pending, onSignOut }) {
  const { t } = useI18n();
  const device = deviceLabel(session, t);
  const lastActive = session.last_seen_at ?? session.created_at;
  const relative = lastActive ? relativeTime(lastActive, language) : null;
  const buttonLabel = session.current ? t("Sign out here") : t("Sign out");
  const accessibleName = session.current ? t("Sign out here ({device})", { device }) : t("Sign out {device}", { device });

  return (
    <li className="flex flex-col gap-3 py-4 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex min-w-0 items-start gap-3">
        <Monitor size={20} className="mt-0.5 shrink-0 text-muted" aria-hidden="true" />
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="break-words text-sm font-semibold text-ink">{device}</span>
            {session.current && <Badge tone="brand">{t("This device")}</Badge>}
          </div>
          <p className="mt-0.5 text-xs text-muted">
            <span>{countryName(session.country, language, t)}</span>
            {relative && (
              <>
                <span aria-hidden="true"> · </span>
                <time dateTime={lastActive} title={fullDate(lastActive, language)}>
                  {t("Last active {when}", { when: relative })}
                </time>
              </>
            )}
          </p>
        </div>
      </div>
      <button
        type="button"
        onClick={() => onSignOut(session)}
        disabled={busy}
        aria-label={accessibleName}
        className="btn-ghost inline-flex shrink-0 items-center justify-center gap-2 self-start text-sm font-semibold min-h-11 md:min-h-0 disabled:opacity-40 sm:self-auto"
      >
        {pending ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <LogOut size={16} aria-hidden="true" />}
        {buttonLabel}
      </button>
    </li>
  );
}

function SessionsSkeleton() {
  return (
    <div className="space-y-4" aria-hidden="true">
      {[0, 1].map((row) => (
        <div key={row} className="flex items-center gap-3">
          <Skeleton w="1.25rem" h="1.25rem" rounded="0.375rem" />
          <div className="flex-1 space-y-2">
            <Skeleton h="0.9rem" w="45%" />
            <Skeleton h="0.75rem" w="30%" />
          </div>
          <Skeleton w="5.5rem" h="2.25rem" rounded="999px" />
        </div>
      ))}
    </div>
  );
}

export default function SessionsCard() {
  const { t, language } = useI18n();
  const { logout } = useAuth();
  const queryClient = useQueryClient();
  const [notice, setNotice] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [signingOutHere, setSigningOutHere] = useState(false);

  const sessionsQuery = useQuery({ queryKey: SESSIONS_KEY, queryFn: fetchSessions, retry: false });
  const sessions = sessionsQuery.data ?? [];
  const refetchList = () => queryClient.invalidateQueries({ queryKey: SESSIONS_KEY });

  const revokeOne = useMutation({
    mutationFn: revokeSession,
    onMutate: () => { setNotice(null); setActionError(null); },
    // A 404 means it was already gone (ended elsewhere, expired): same outcome.
    onError: (error) => {
      if (error?.response?.status !== 404) setActionError(t("We couldn't sign that device out. Please try again."));
    },
    onSettled: refetchList,
  });

  const revokeOthers = useMutation({
    mutationFn: revokeOtherSessions,
    onMutate: () => { setNotice(null); setActionError(null); },
    onSuccess: (data) => {
      const count = Number(data?.revoked) || 0;
      if (count === 0) setNotice(t("No other devices were signed in."));
      else if (count === 1) setNotice(t("Signed out 1 other device."));
      else setNotice(t("Signed out {count} other devices.", { count }));
    },
    onError: () => setActionError(t("We couldn't sign those devices out. Please try again.")),
    onSettled: refetchList,
  });

  // Signing out this device is the normal log-out: it ends the session on the
  // server, then AuthProvider forgets the account and the app shows /login.
  const signOutHere = async () => {
    setNotice(null);
    setActionError(null);
    setSigningOutHere(true);
    try {
      await logout();
    } catch {
      setActionError(t("Could not sign out. You are still signed in. Please try again."));
      setSigningOutHere(false);
    }
  };

  const handleSignOut = (session) => {
    if (session.current) signOutHere();
    else revokeOne.mutate(session.id);
  };

  const busy = revokeOne.isPending || revokeOthers.isPending || signingOutHere;
  const hasOthers = sessions.some((session) => !session.current);

  return (
    <div className="space-y-4 rounded-xl border border-surface-border bg-surface-card p-6">
      <div>
        <h3 id="settings-sessions-heading" className="text-lg font-semibold">{t("Signed-in devices")}</h3>
        <p className="mt-0.5 text-sm text-muted">{t("These devices are signed in to your account. Sign out any you don't recognise.")}</p>
      </div>

      <AsyncSection
        isLoading={sessionsQuery.isLoading}
        error={sessionsQuery.data ? null : sessionsQuery.error}
        onRetry={() => sessionsQuery.refetch()}
        loading={<SessionsSkeleton />}
        isEmpty={sessions.length === 0}
        empty={<p className="text-sm text-muted">{t("No signed-in devices found.")}</p>}
      >
        <ul aria-labelledby="settings-sessions-heading" className="divide-y divide-surface-border">
          {sessions.map((session) => (
            <SessionRow
              key={session.id}
              session={session}
              language={language}
              busy={busy}
              pending={session.current ? signingOutHere : revokeOne.isPending && revokeOne.variables === session.id}
              onSignOut={handleSignOut}
            />
          ))}
        </ul>
      </AsyncSection>

      {actionError && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-loss/30 bg-loss/10 px-4 py-3 text-sm text-loss">
          <AlertCircle size={16} className="shrink-0" aria-hidden="true" />{actionError}
        </div>
      )}
      {/* Always in the page, so a screen reader announces the change. */}
      <div role="status" aria-live="polite">
        {notice && (
          <p className="flex items-center gap-2 rounded-lg border border-gain/30 bg-gain/10 px-4 py-3 text-sm text-gain">
            <CheckCircle2 size={16} className="shrink-0" aria-hidden="true" />{notice}
          </p>
        )}
      </div>

      {hasOthers && (
        <div className="border-t border-surface-border pt-4">
          <button
            type="button"
            onClick={() => revokeOthers.mutate()}
            disabled={busy}
            className="btn-ghost inline-flex items-center justify-center gap-2 text-sm font-semibold text-loss min-h-11 md:min-h-0 disabled:opacity-40"
          >
            {revokeOthers.isPending ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <LogOut size={16} aria-hidden="true" />}
            {t("Sign out all other devices")}
          </button>
        </div>
      )}
    </div>
  );
}
