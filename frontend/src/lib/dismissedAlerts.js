// Which attention signals the user has dismissed on the Dashboard. Kept per
// device and per portfolio in localStorage (same `sb_` prefix as the other
// preferences), so a dismissed signal stays gone after a reload.
//
// A signal is identified by its stable id plus, for dated events (ex-dividend,
// earnings), the event date: next quarter's dividend is a new event and must
// not be hidden by dismissing this quarter's.

import { useCallback, useState } from "react";

const KEY_PREFIX = "sb_dismissed_alerts:";
const MAX_STORED = 500;

export const alertKey = (alert) => (alert.date ? `${alert.id}@${alert.date}` : alert.id);

const storageKey = (scope) => `${KEY_PREFIX}${scope || "default"}`;

export function readDismissedAlerts(scope) {
  try {
    const value = JSON.parse(localStorage.getItem(storageKey(scope)) || "[]");
    return new Set(Array.isArray(value) ? value.filter((key) => typeof key === "string") : []);
  } catch {
    return new Set();
  }
}

/** Returns the new set. Never throws: with storage blocked (private window)
 *  the dismissal still holds for the rest of this visit via the returned set. */
export function dismissAlert(scope, alert) {
  const next = new Set(readDismissedAlerts(scope)).add(alertKey(alert));
  try {
    // Oldest entries drop first (a Set keeps insertion order).
    localStorage.setItem(storageKey(scope), JSON.stringify([...next].slice(-MAX_STORED)));
  } catch {
    // Storage blocked: see above.
  }
  return next;
}

/** The page owns this state (not the cards) so it can drop the whole block
 *  once every signal is dismissed. Re-reads storage when the portfolio changes. */
export function useDismissedAlerts(scope) {
  const [state, setState] = useState(() => ({ scope, keys: readDismissedAlerts(scope) }));
  const keys = state.scope === scope ? state.keys : readDismissedAlerts(scope);
  const dismiss = useCallback((alert) => setState({ scope, keys: dismissAlert(scope, alert) }), [scope]);
  const isDismissed = useCallback((alert) => keys.has(alertKey(alert)), [keys]);
  return { isDismissed, dismiss };
}
