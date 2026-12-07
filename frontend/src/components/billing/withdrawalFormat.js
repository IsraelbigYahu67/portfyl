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

// A calendar date "YYYY-MM-DD" (the server's `last_day`: the last day of the
// 14-day period in the Czech calendar) as text in the page language. It is a
// date, not an instant, so it is read as UTC noon and formatted in UTC: no
// browser time zone can shift it to a neighbouring day. A missing or malformed
// value gives null.
export function calendarDayText(day, language = "en") {
  const match = typeof day === "string" ? /^(\d{4})-(\d{2})-(\d{2})$/.exec(day) : null;
  if (!match) return null;
  const [year, month, dayOfMonth] = match.slice(1).map(Number);
  const date = new Date(Date.UTC(year, month - 1, dayOfMonth, 12));
  // Rejects impossible dates such as 2026-02-31, which Date would roll over.
  if (date.getUTCFullYear() !== year || date.getUTCMonth() !== month - 1 || date.getUTCDate() !== dayOfMonth) return null;
  return new Intl.DateTimeFormat(language, {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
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
