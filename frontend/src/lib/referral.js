// The referral code a visitor arrived with (growth plan G5): a link such as
// https://portfyl.com/?ref=<code> carries it, and it is sent once to
// POST /auth/session as `referral_code` when the account is created.
//
// PRIVACY RULE (legal review 2026-12-06, ePrivacy art. 5(3) / Act 127/2005
// section 89(3)): the code is NEVER written to the visitor's device. It does not
// serve the service the visitor asked for (it serves the referrer's reward), so
// storing it in localStorage, sessionStorage or a cookie would need consent.
// It lives only in a module-level variable (memory) for the life of the current
// page, and travels between pages inside the link itself:
//   1. portfyl.com/?ref=<code>      -> captured into memory, ?ref= removed from
//                                      the address bar;
//   2. a click on a sign-up link     -> the code is added to the cross-origin
//                                      app.portfyl.com/register?ref=<code> link
//                                      at click time (carryReferralToRegisterLink);
//   3. app.portfyl.com/register      -> read from ?ref= into memory, kept while
//                                      the SPA stays loaded (e-mail/password
//                                      sign-up, Google popup), then sent to
//                                      /auth/session and forgotten.
// Never read by the analytics client and never put into an event.
//
// Accepted losses (privacy wins over attribution): a full page reload, opening
// another public page in a new load, or following the e-mail verification link
// (a fresh page load, often on another device) forgets the code, so such a
// sign-up is not attributed to the referrer. Nothing is recovered from storage.

// Same value as APP_ORIGIN in signupIntent.js. Not imported from there: api.js
// imports this module, and signupIntent pulls in the whole i18n/broker chain.
const APP_ORIGIN = import.meta.env.VITE_APP_ORIGIN || "https://app.portfyl.com";

// Written by versions before 2026-12-06, which kept the code in localStorage for
// 30 days. Only ever removed now, never written or read.
export const LEGACY_REFERRAL_STORAGE_KEY = "portfyl_referral_code";
export const REFERRAL_PARAM = "ref";

const CODE_PATTERN = /^[A-Za-z0-9_-]{1,64}$/;

// Only a plausible opaque code is kept; anything else is dropped without a trace.
export function normalizeReferralCode(value) {
  return typeof value === "string" && CODE_PATTERN.test(value) ? value : null;
}

// Referrals exist only in the cloud edition (the local one has no public pages).
const referralsEnabled = () => import.meta.env.VITE_PORTFYL_EDITION === "cloud";

// The only place the code is held: memory, gone when the page is.
let memoryCode = null;

export function rememberReferralCode(value) {
  const code = normalizeReferralCode(value);
  if (code) memoryCode = code;
}

export function readReferralCode() {
  return memoryCode;
}

export function clearReferralCode() {
  memoryCode = null;
}

// Removing is not storing: drops the value an older version left on the device.
function removeLegacyStoredCode() {
  try {
    localStorage.removeItem(LEGACY_REFERRAL_STORAGE_KEY);
  } catch {
    /* Storage may be unavailable; there is nothing to remove. */
  }
}

// The code in the URL, if it is a plausible one.
export function referralFromSearch(searchParams) {
  return normalizeReferralCode(searchParams?.get(REFERRAL_PARAM));
}

// Runs once when the page loads (main.jsx). Keeps a valid ?ref= in memory and removes
// the parameter from the address bar, valid or not, so the code is not left in
// a bookmark, a shared URL or a screenshot.
export function captureReferralFromLocation() {
  if (!referralsEnabled() || typeof window === "undefined") return;
  removeLegacyStoredCode();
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
// origins, so a code held in memory on the first cannot be read on the second. The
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
