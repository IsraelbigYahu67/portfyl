// Date formatting for the right of withdrawal.

// The statutory 14 days end at the end of a calendar day in Czech time (the
// server stores that moment in UTC), so the deadline is always shown as that
// Prague calendar day, wherever the browser is. A missing or unparsable value
// gives null.
export function withdrawalDate(iso, language = "en") {
  if (!iso) return null;
  const date = new Date(iso);
  if (!Number.isFinite(date.getTime())) return null;
  return new Intl.DateTimeFormat(language, {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "Europe/Prague",
  }).format(date);
}

// The moment a withdrawal was received, with date, time and the time zone
// (the confirmation must say when exactly), in the person's own locale and
// time zone. Null when the server did not send it.
export function receivedAtText(iso, language = "en") {
  if (!iso) return null;
  const date = new Date(iso);
  if (!Number.isFinite(date.getTime())) return null;
  return new Intl.DateTimeFormat(language, {
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    timeZoneName: "short",
  }).format(date);
}
