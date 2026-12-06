// Small helpers shared by the billing UI (pricing page, banners, dialogs).

// A spelled-out date, or null for a missing or unparsable value. Month names
// sit inside translated sentences, so they follow the app language.
export function longDate(iso, language = "en") {
  if (!iso) return null;
  const date = new Date(iso);
  if (!Number.isFinite(date.getTime())) return null;
  return new Intl.DateTimeFormat(language, { day: "numeric", month: "long", year: "numeric" }).format(date);
}

// The billing routes answer errors as { detail: { code } }; a few older ones
// use a flat { code }. Returns null when the response carries neither.
export function billingErrorCode(error) {
  const body = error?.response?.data;
  return body?.detail?.code ?? body?.code ?? null;
}
