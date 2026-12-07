import {
  api,
  applyRequestInterceptors,
  cancelSubscription,
  fetchDowngradePreview,
  setActivePortfolioId,
  startCheckout,
  fetchWithdrawalPreview,
  withdrawFromContract,
} from "./api";

afterEach(() => {
  setActivePortfolioId(null);
  vi.restoreAllMocks();
});

describe("billing calls", () => {
  it("never injects portfolio_id into the new billing routes", async () => {
    setActivePortfolioId("11111111-1111-4111-8111-111111111111");
    for (const url of ["/billing/withdraw", "/billing/cancel", "/billing/downgrade-preview", "/billing/withdrawal-preview"]) {
      const config = await applyRequestInterceptors({ method: "post", url, params: {} });
      expect(config.params.portfolio_id).toBeUndefined();
    }
  });

  it("startCheckout sends the app language when given and stays compatible without it", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: { url: "https://x" } });

    await startCheckout("pro", "cs", true);
    expect(post).toHaveBeenLastCalledWith("/billing/checkout", { plan: "pro", accept_immediate_start: true, lang: "cs" });

    await startCheckout("investor", undefined, true);
    expect(post).toHaveBeenLastCalledWith("/billing/checkout", { plan: "investor", accept_immediate_start: true });
  });

  it("startCheckout sends the checkbox value as it is and never assumes consent", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: { url: "https://x" } });

    await startCheckout("pro", "en", false);
    expect(post).toHaveBeenLastCalledWith("/billing/checkout", { plan: "pro", accept_immediate_start: false, lang: "en" });

    // No value at all counts as no consent, and so does anything but a real `true`.
    await startCheckout("pro", "en");
    expect(post).toHaveBeenLastCalledWith("/billing/checkout", { plan: "pro", accept_immediate_start: false, lang: "en" });
    await startCheckout("pro", "en", "yes");
    expect(post).toHaveBeenLastCalledWith("/billing/checkout", { plan: "pro", accept_immediate_start: false, lang: "en" });
  });

  it("fetchWithdrawalPreview reads the amounts from the server", async () => {
    const get = vi.spyOn(api, "get").mockResolvedValue({ data: { refund_cents: 850, retained_cents: 149 } });

    await expect(fetchWithdrawalPreview()).resolves.toEqual({ refund_cents: 850, retained_cents: 149 });
    expect(get).toHaveBeenCalledWith("/billing/withdrawal-preview");
  });

  it("withdrawFromContract posts the language and returns the body", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: { withdrawal: { refunded: true } } });

    await expect(withdrawFromContract("de")).resolves.toEqual({ withdrawal: { refunded: true } });
    expect(post).toHaveBeenCalledWith("/billing/withdraw", { lang: "de" });

    await withdrawFromContract();
    expect(post).toHaveBeenLastCalledWith("/billing/withdraw", {});
  });

  it("withdrawFromContract sends the form's name and e-mail, trimmed, and leaves empty ones out", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: {} });

    await withdrawFromContract("cs", { fullName: "  Jana Nováková ", contactEmail: " jana@example.com " });
    expect(post).toHaveBeenLastCalledWith("/billing/withdraw", {
      lang: "cs",
      full_name: "Jana Nováková",
      contact_email: "jana@example.com",
    });

    await withdrawFromContract("cs", { fullName: "   ", contactEmail: "" });
    expect(post).toHaveBeenLastCalledWith("/billing/withdraw", { lang: "cs" });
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
