import { describe, expect, it } from "vitest";
import { sanitizeEvent } from "./eventContract";

// web_vital (audit 168): a performance measurement with no URL and no user data.
describe("web_vital event", () => {
  const valid = { metric: "INP", value: 184, rating: "needs-improvement", page: "app" };

  it("accepts every metric, rating and page kind", () => {
    for (const metric of ["LCP", "INP", "CLS", "FCP", "TTFB"]) {
      expect(sanitizeEvent("web_vital", { ...valid, metric }, { strict: true }).properties.metric).toBe(metric);
    }
    for (const rating of ["good", "needs-improvement", "poor"]) {
      expect(sanitizeEvent("web_vital", { ...valid, rating }, { strict: true }).properties.rating).toBe(rating);
    }
    for (const page of ["landing", "content", "app"]) {
      expect(sanitizeEvent("web_vital", { ...valid, page }, { strict: true }).properties.page).toBe(page);
    }
  });

  it("rounds the value to three decimals (CLS is a small score)", () => {
    expect(sanitizeEvent("web_vital", { ...valid, metric: "CLS", value: 0.123456 }, { strict: true }).properties.value).toBe(0.123);
    expect(sanitizeEvent("web_vital", { ...valid, value: 0 }, { strict: true }).properties.value).toBe(0);
  });

  it.each([
    [{ ...valid, metric: "FID" }, "metric"],
    [{ ...valid, rating: "ok" }, "rating"],
    [{ ...valid, page: "/stock/AAPL" }, "page"],
    [{ ...valid, value: -1 }, "value"],
    [{ ...valid, value: Number.NaN }, "value"],
    [{ ...valid, value: Infinity }, "value"],
    [{ ...valid, value: "184" }, "value"],
    [{ ...valid, value: 1e9 }, "value"],
  ])("rejects %j", (properties, property) => {
    expect(() => sanitizeEvent("web_vital", properties, { strict: true })).toThrow(new RegExp(property));
    expect(sanitizeEvent("web_vital", properties, { strict: false })).toBeNull();
  });

  it("never lets a URL, a path or an id ride along", () => {
    expect(() => sanitizeEvent("web_vital", { ...valid, url: "https://app.portfyl.com/stock/AAPL" }, { strict: true })).toThrow(/url/);
    expect(sanitizeEvent("web_vital", { ...valid, url: "x", id: "v4-1" }, { strict: false }).properties).toEqual(valid);
  });
});
