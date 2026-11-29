// The referral code a visitor arrived with (growth plan G5): a link such as
// https://portfyl.com/?ref=<code> is captured on the first page, remembered on
// this device only until the account exists, sent once to POST /auth/session
// as `referral_code`, and then deleted.
//
// Deliberately NOT a cookie and NOT analytics: it is stored in localStorage
// (like the broker chosen on the landing page, see signupIntent.js), never read
// by the analytics client, and never put into an event. Without it the
// referrer's reward could not be granted, so it is functionally necessary and
// kept only as long as that purpose needs (REFERRAL_TTL_MS).

// Same value as APP_ORIGIN in signupIntent.js. Not imported from there: api.js
// imports this module, and signupIntent pulls in the whole i18n/broker chain.
const APP_ORIGIN = import.meta.env.VITE_APP_ORIGIN || "https://app.portfyl.com";

export const REFERRAL_STORAGE_KEY = "portfyl_referral_code";
export const REFERRAL_PARAM = "ref";
// A visitor who has not registered within a month is no longer carrying a code.
export const REFERRAL_TTL_MS = 30 * 24 * 60 * 60 * 1000;

const CODE_PATTERN = /^[A-Za-z0-9_-]{1,64}$/;

// Only a plausible opaque code is kept; anything else is dropped without a trace.
export function normalizeReferralCode(value) {
  return typeof value === "string" && CODE_PATTERN.test(value) ? value : null;
}

// Referrals exist only in the cloud edition (the local one has no public pages).
const referralsEnabled = () => import.meta.env.VITE_PORTFYL_EDITION === "cloud";

export function rememberReferralCode(value, now = Date.now()) {
  const code = normalizeReferralCode(value);
  if (!code) return;
  try {
    localStorage.setItem(REFERRAL_STORAGE_KEY, JSON.stringify({ code, savedAt: now }));
  } catch {
    /* Storage may be unavailable (private browsing); the code is then lost. */
  }
}

// Re-validated on every read: the stored value is not trusted.
export function readReferralCode(now = Date.now()) {
  try {
    const raw = localStorage.getItem(REFERRAL_STORAGE_KEY);
    if (!raw) return null;
    const stored = JSON.parse(raw);
    const code = normalizeReferralCode(stored?.code);
    const fresh = Number.isFinite(stored?.savedAt) && now - stored.savedAt >= 0 && now - stored.savedAt <= REFERRAL_TTL_MS;
    if (code && fresh) return code;
    clearReferralCode();
    return null;
  } catch {
    return null;
  }
}

export function clearReferralCode() {
  try {
    localStorage.removeItem(REFERRAL_STORAGE_KEY);
  } catch {
    /* Storage may be unavailable; there is nothing to clear. */
  }
}

// The code a registration would carry: the one in the URL, else the one remembered.
export function referralFromSearch(searchParams) {
  return normalizeReferralCode(searchParams?.get(REFERRAL_PARAM));
}

// Runs once when the page loads (main.jsx). Remembers a valid ?ref= and removes
// the parameter from the address bar, valid or not, so the code is not left in
// a bookmark, a shared URL or a screenshot.
export function captureReferralFromLocation() {
  if (!referralsEnabled() || typeof window === "undefined") return;
  try {
    const url = new URL(window.location.href);
    if (!url.searchParams.has(REFERRAL_PARAM)) return;
    rememberReferralCode(url.searchParams.get(REFERRAL_PARAM));
    url.searchParams.delete(REFERRAL_PARAM);
    window.history.replaceState(window.history.state, "", `${url.pathname}${url.search}${url.hash}`);
  } catch {
    /* A malformed URL or a blocked history API leaves the page as it is. */
  }
}

// The public pages (portfyl.com) and the app (app.portfyl.com) are different
// origins, so a code remembered on the first cannot be read on the second. The
// sign-up links are therefore given the code at the moment they are used (not
// while rendering, which would differ from the prerendered HTML).
function carryReferralToRegisterLink(event) {
  try {
    const anchor = event.target?.closest?.("a[href]");
    if (!anchor) return;
    const code = readReferralCode();
    if (!code) return;
    const url = new URL(anchor.href, window.location.href);
    if (url.pathname !== "/register" || url.searchParams.has(REFERRAL_PARAM)) return;
    if (url.origin === window.location.origin || url.origin !== new URL(APP_ORIGIN).origin) return;
    url.searchParams.set(REFERRAL_PARAM, code);
    anchor.href = url.toString();
  } catch {
    /* Never block a click over this. */
  }
}

export function initReferralCapture() {
  if (!referralsEnabled() || typeof window === "undefined") return () => {};
  captureReferralFromLocation();
  const events = ["click", "auxclick", "contextmenu"];
  events.forEach((name) => document.addEventListener(name, carryReferralToRegisterLink, true));
  return () => events.forEach((name) => document.removeEventListener(name, carryReferralToRegisterLink, true));
}
