export const CONSENT_STATES = Object.freeze({
  PENDING: "pending",
  ACCEPTED: "accepted",
  REJECTED: "rejected",
});

export const ANALYTICS_CONSENT_COOKIE = "portfyl_analytics_consent";

// Version of the consent text the visitor saw (the banner and the privacy
// notice's analytics wording). Bump it whenever that wording changes, so a
// stored decision can be tied to the text it was given for.
export const ANALYTICS_CONSENT_VERSION = "2026-12-19";

function isProductionHost(hostname) {
  return hostname === "portfyl.com" || hostname.endsWith(".portfyl.com");
}

function cookieAttributes(hostname, maxAge) {
  const attributes = [];
  if (isProductionHost(hostname)) attributes.push("Domain=.portfyl.com");
  attributes.push("Path=/", `Max-Age=${maxAge}`, "SameSite=Lax");
  if (isProductionHost(hostname)) attributes.push("Secure");
  return attributes.join("; ");
}

function readCookieValue(documentRef) {
  return documentRef.cookie
    .split(";")
    .map((part) => part.trim())
    .find((part) => part.startsWith(`${ANALYTICS_CONSENT_COOKIE}=`))
    ?.slice(ANALYTICS_CONSENT_COOKIE.length + 1);
}

// The cookie holds "<accepted|rejected>.<version>.<unix seconds>" so the
// decision can be proven later. The older format, a bare "accepted" or
// "rejected", is still a valid decision (version and time unknown).
// The build-time prerender has no document; consent is then still pending.
export function getAnalyticsConsentRecord(documentRef = typeof document === "undefined" ? null : document) {
  const pending = { value: CONSENT_STATES.PENDING, version: null, at: null };
  if (!documentRef) return pending;
  const raw = readCookieValue(documentRef);
  if (!raw) return pending;
  const [value, version, at] = raw.split(".");
  if (value !== CONSENT_STATES.ACCEPTED && value !== CONSENT_STATES.REJECTED) return pending;
  const seconds = /^\d+$/.test(at ?? "") ? Number(at) : null;
  return { value, version: version || null, at: seconds };
}

// Only the decision, as callers have always read it.
export function getAnalyticsConsent(documentRef = typeof document === "undefined" ? null : document) {
  return getAnalyticsConsentRecord(documentRef).value;
}

export function setAnalyticsConsent(
  consent,
  { documentRef = document, hostname = window.location.hostname, nowMs = Date.now() } = {},
) {
  if (consent !== CONSENT_STATES.ACCEPTED && consent !== CONSENT_STATES.REJECTED) {
    throw new TypeError("Analytics consent must be accepted or rejected");
  }
  const seconds = Math.floor(nowMs / 1000);
  const value = `${consent}.${ANALYTICS_CONSENT_VERSION}.${seconds}`;
  documentRef.cookie = `${ANALYTICS_CONSENT_COOKIE}=${value}; ${cookieAttributes(hostname, 15_552_000)}`;
  return consent;
}

export function clearAnalyticsConsent({ documentRef = document, hostname = window.location.hostname } = {}) {
  documentRef.cookie = `${ANALYTICS_CONSENT_COOKIE}=; ${cookieAttributes(hostname, 0)}`;
}
