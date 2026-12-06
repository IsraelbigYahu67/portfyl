import {
  api,
  applyRequestInterceptors,
  cancelSubscription,
  fetchDowngradePreview,
  setActivePortfolioId,
  startCheckout,
  withdrawFromContract,
} from "./api";

afterEach(() => {
  setActivePortfolioId(null);
  vi.restoreAllMocks();
});

describe("billing calls", () => {
  it("never injects portfolio_id into the new billing routes", async () => {
    setActivePortfolioId("11111111-1111-4111-8111-111111111111");
    for (const url of ["/billing/withdraw", "/billing/cancel", "/billing/downgrade-preview"]) {
      const config = await applyRequestInterceptors({ method: "post", url, params: {} });
      expect(config.params.portfolio_id).toBeUndefined();
    }
  });

  it("startCheckout sends the app language when given and stays compatible without it", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: { url: "https://x" } });

    await startCheckout("pro", "cs");
    expect(post).toHaveBeenLastCalledWith("/billing/checkout", { plan: "pro", accept_immediate_start: true, lang: "cs" });

    await startCheckout("investor");
    expect(post).toHaveBeenLastCalledWith("/billing/checkout", { plan: "investor", accept_immediate_start: true });
  });

  it("withdrawFromContract posts the language and returns the body", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: { withdrawal: { refunded: true } } });

    await expect(withdrawFromContract("de")).resolves.toEqual({ withdrawal: { refunded: true } });
    expect(post).toHaveBeenCalledWith("/billing/withdraw", { lang: "de" });

    await withdrawFromContract();
    expect(post).toHaveBeenLastCalledWith("/billing/withdraw", {});
  });

  it("cancelSubscription sends only what the person gave", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: {} });

    await cancelSubscription({ reason: "other", comment: "too slow", lang: "en" });
    expect(post).toHaveBeenLastCalledWith("/billing/cancel", { reason: "other", comment: "too slow", lang: "en" });

    await cancelSubscription({ lang: "en" });
    expect(post).toHaveBeenLastCalledWith("/billing/cancel", { lang: "en" });

    await cancelSubscription({ comment: "orphan comment" });
    expect(post).toHaveBeenLastCalledWith("/billing/cancel", {});
  });

  it("fetchDowngradePreview asks for the target plan", async () => {
    const get = vi.spyOn(api, "get").mockResolvedValue({ data: { lost_capabilities: [], read_only: [] } });

    await expect(fetchDowngradePreview("free")).resolves.toEqual({ lost_capabilities: [], read_only: [] });
    expect(get).toHaveBeenCalledWith("/billing/downgrade-preview", { params: { plan: "free" } });
  });
});
