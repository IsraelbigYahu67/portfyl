import { describe, expect, it } from "vitest";
import {
  ANALYTICS_CONSENT_COOKIE,
  ANALYTICS_CONSENT_VERSION,
  CONSENT_STATES,
  clearAnalyticsConsent,
  getAnalyticsConsent,
  getAnalyticsConsentRecord,
  setAnalyticsConsent,
} from "./consent";

function cookieDocument(initial = "") {
  return { cookie: initial };
}

describe("analytics consent cookie", () => {
  it("defaults missing and invalid cookies to pending", () => {
    expect(getAnalyticsConsent(cookieDocument())).toBe(CONSENT_STATES.PENDING);
    expect(getAnalyticsConsent(cookieDocument(`${ANALYTICS_CONSENT_COOKIE}=unexpected`))).toBe(CONSENT_STATES.PENDING);
    expect(getAnalyticsConsent(cookieDocument(`other=value; ${ANALYTICS_CONSENT_COOKIE}=accepted`))).toBe(CONSENT_STATES.ACCEPTED);
  });

  it.each([CONSENT_STATES.ACCEPTED, CONSENT_STATES.REJECTED])("round-trips %s", (consent) => {
    const documentRef = cookieDocument();
    setAnalyticsConsent(consent, { documentRef, hostname: "localhost" });
    expect(getAnalyticsConsent(documentRef)).toBe(consent);
  });

  it("writes the production cross-subdomain cookie attributes", () => {
    const documentRef = cookieDocument();
    setAnalyticsConsent(CONSENT_STATES.ACCEPTED, { documentRef, hostname: "app.portfyl.com", nowMs: 1_766_150_400_999 });
    expect(documentRef.cookie).toBe(`${ANALYTICS_CONSENT_COOKIE}=accepted.${ANALYTICS_CONSENT_VERSION}.1766150400; Domain=.portfyl.com; Path=/; Max-Age=15552000; SameSite=Lax; Secure`);
  });

  it("omits Domain and Secure on localhost", () => {
    const documentRef = cookieDocument();
    setAnalyticsConsent(CONSENT_STATES.REJECTED, { documentRef, hostname: "localhost", nowMs: 1_766_150_400_000 });
    expect(documentRef.cookie).toBe(`${ANALYTICS_CONSENT_COOKIE}=rejected.${ANALYTICS_CONSENT_VERSION}.1766150400; Path=/; Max-Age=15552000; SameSite=Lax`);
  });

  it("clears the choice with matching scope attributes", () => {
    const documentRef = cookieDocument();
    clearAnalyticsConsent({ documentRef, hostname: "portfyl.com" });
    expect(documentRef.cookie).toBe(`${ANALYTICS_CONSENT_COOKIE}=; Domain=.portfyl.com; Path=/; Max-Age=0; SameSite=Lax; Secure`);
  });

  it("rejects attempts to write a non-decision state", () => {
    expect(() => setAnalyticsConsent(CONSENT_STATES.PENDING, { documentRef: cookieDocument(), hostname: "localhost" })).toThrow(/consent/i);
  });

  it("stores_version_and_timestamp: the cookie value is <state>.<version>.<unix seconds>", () => {
    expect(ANALYTICS_CONSENT_VERSION).toBe("2026-12-19");
    const documentRef = cookieDocument();
    setAnalyticsConsent(CONSENT_STATES.ACCEPTED, { documentRef, hostname: "localhost", nowMs: 1_766_150_400_999 });
    expect(documentRef.cookie).toContain(`${ANALYTICS_CONSENT_COOKIE}=accepted.2026-12-19.1766150400;`);
    expect(getAnalyticsConsent(documentRef)).toBe(CONSENT_STATES.ACCEPTED);
    expect(getAnalyticsConsentRecord(documentRef)).toEqual({
      value: CONSENT_STATES.ACCEPTED,
      version: "2026-12-19",
      at: 1766150400,
    });
  });

  it("stamps the current time when no time is given", () => {
    const documentRef = cookieDocument();
    const before = Math.floor(Date.now() / 1000);
    setAnalyticsConsent(CONSENT_STATES.REJECTED, { documentRef, hostname: "localhost" });
    const record = getAnalyticsConsentRecord(documentRef);
    expect(record.value).toBe(CONSENT_STATES.REJECTED);
    expect(record.at).toBeGreaterThanOrEqual(before);
    expect(record.at).toBeLessThanOrEqual(Math.floor(Date.now() / 1000));
  });

  it("reads_legacy_value: a bare accepted or rejected cookie is still a valid choice", () => {
    for (const legacy of [CONSENT_STATES.ACCEPTED, CONSENT_STATES.REJECTED]) {
      const documentRef = cookieDocument(`${ANALYTICS_CONSENT_COOKIE}=${legacy}`);
      expect(getAnalyticsConsent(documentRef)).toBe(legacy);
      expect(getAnalyticsConsentRecord(documentRef)).toEqual({ value: legacy, version: null, at: null });
    }
  });

  it("treats a malformed versioned value as pending", () => {
    expect(getAnalyticsConsent(cookieDocument(`${ANALYTICS_CONSENT_COOKIE}=maybe.2026-12-19.1766150400`))).toBe(CONSENT_STATES.PENDING);
    expect(getAnalyticsConsentRecord(cookieDocument(`${ANALYTICS_CONSENT_COOKIE}=maybe.2026-12-19.1`))).toEqual({
      value: CONSENT_STATES.PENDING,
      version: null,
      at: null,
    });
  });

  it("keeps a decision whose version or time part is damaged, without inventing them", () => {
    const documentRef = cookieDocument(`${ANALYTICS_CONSENT_COOKIE}=accepted.2026-12-19.soon`);
    expect(getAnalyticsConsent(documentRef)).toBe(CONSENT_STATES.ACCEPTED);
    expect(getAnalyticsConsentRecord(documentRef)).toEqual({ value: CONSENT_STATES.ACCEPTED, version: "2026-12-19", at: null });
  });
});
