// Where users get help and what we promise about it. The address is the one the
// legal pages and the sign-up check already name; the response time is a
// commitment to customers, so it lives here once and the owner confirms it
// (docs/superpowers/plans/2026-12-10-portfyl-w10-changelog-contact.md).
export const SUPPORT_EMAIL = "support@portfyl.com";

// "within N business days" on the Help & contact page.
export const SUPPORT_RESPONSE_BUSINESS_DAYS = 2;

export function supportMailto({ subject, body }) {
  const query = new URLSearchParams({ subject, body }).toString().replace(/\+/g, "%20");
  return `mailto:${SUPPORT_EMAIL}?${query}`;
}
