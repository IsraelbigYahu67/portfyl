import { describe, expect, it } from "vitest";

import { SUPPORT_EMAIL, SUPPORT_RESPONSE_BUSINESS_DAYS, supportMailto } from "./support";

describe("support config", () => {
  it("uses the address from the legal pages", () => {
    expect(SUPPORT_EMAIL).toBe("support@portfyl.com");
  });

  it("promises a whole number of business days, 2 by default", () => {
    expect(SUPPORT_RESPONSE_BUSINESS_DAYS).toBe(2);
  });

  it("builds a mailto link with an encoded subject and body", () => {
    const href = supportMailto({ subject: "Help & more", body: "Line 1\nLine 2" });
    expect(href.startsWith("mailto:support@portfyl.com?")).toBe(true);
    const params = new URLSearchParams(href.split("?")[1]);
    expect(params.get("subject")).toBe("Help & more");
    expect(params.get("body")).toBe("Line 1\nLine 2");
  });
});
