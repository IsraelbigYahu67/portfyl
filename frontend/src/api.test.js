import { afterEach, describe, expect, it } from "vitest";

import * as apiModule from "./api";
import { COMBINED_PORTFOLIO_ID, applyRequestInterceptors, setActivePortfolioId } from "./api";

describe("combined portfolio sentinel", () => {
  afterEach(() => setActivePortfolioId(null));

  it("is exactly the string all", () => {
    expect(COMBINED_PORTFOLIO_ID).toBe("all");
  });

  it("is sent as portfolio_id on reads while All portfolios is active", () => {
    setActivePortfolioId(COMBINED_PORTFOLIO_ID);
    const config = applyRequestInterceptors({ method: "get", url: "/portfolio/summary", headers: {} });
    expect(config.params.portfolio_id).toBe("all");
  });

  it("explicit portfolio_id is not overwritten", () => {
    setActivePortfolioId(COMBINED_PORTFOLIO_ID);
    const config = applyRequestInterceptors({
      method: "delete",
      url: "/portfolio/transactions/x",
      headers: {},
      params: { portfolio_id: "p2" },
    });
    expect(config.params.portfolio_id).toBe("p2");
  });

  it("still injects the active id when the caller passes other params only", () => {
    setActivePortfolioId("p1");
    const config = applyRequestInterceptors({ method: "get", url: "/portfolio/holdings", headers: {}, params: { currency: "CZK" } });
    expect(config.params).toEqual({ currency: "CZK", portfolio_id: "p1" });
  });

  it("does not add portfolio_id to portfolio-agnostic prefixes", () => {
    setActivePortfolioId(COMBINED_PORTFOLIO_ID);
    const config = applyRequestInterceptors({ method: "get", url: "/portfolios", headers: {} });
    expect(config.params?.portfolio_id).toBeUndefined();
  });

  it("no longer exports the dead fetchCombinedSummary helper", () => {
    expect(apiModule.fetchCombinedSummary).toBeUndefined();
  });
});
