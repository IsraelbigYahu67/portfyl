import { afterEach, describe, expect, it, vi } from "vitest";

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

describe("downloadWorkspaceExport", () => {
  afterEach(() => vi.restoreAllMocks());

  it("asks for the JSON record by default, with no format parameter", async () => {
    const get = vi.spyOn(apiModule.api, "get").mockResolvedValue({ data: "blob", headers: {} });

    const result = await apiModule.downloadWorkspaceExport();

    expect(get).toHaveBeenCalledWith("/settings/account/export", { responseType: "blob" });
    expect(result.filename).toBe("portfyl-workspace-export.json");
  });

  it("asks for the CSV archive and names it after the server's file name", async () => {
    const get = vi.spyOn(apiModule.api, "get").mockResolvedValue({
      data: "blob",
      headers: { "content-disposition": 'attachment; filename="portfyl-workspace-1.zip"' },
    });

    const result = await apiModule.downloadWorkspaceExport("csv");

    expect(get).toHaveBeenCalledWith("/settings/account/export", { responseType: "blob", params: { format: "csv" } });
    expect(result.filename).toBe("portfyl-workspace-1.zip");
  });

  it("falls back to a .zip name for the CSV archive", async () => {
    vi.spyOn(apiModule.api, "get").mockResolvedValue({ data: "blob", headers: {} });

    expect((await apiModule.downloadWorkspaceExport("csv")).filename).toBe("portfyl-workspace-export.zip");
  });
});

describe("getAllPages", () => {
  afterEach(() => vi.restoreAllMocks());

  const page = (rows, total) => ({ data: rows, headers: total === undefined ? {} : { "x-total-count": String(total) } });

  it("is one request when the list fits the server's first page", async () => {
    const get = vi.spyOn(apiModule.api, "get").mockResolvedValue(page([1, 2, 3], 3));

    expect(await apiModule.getAllPages("/cash")).toEqual([1, 2, 3]);
    expect(get).toHaveBeenCalledTimes(1);
  });

  it("returns a response without the total header as it came (older server)", async () => {
    const get = vi.spyOn(apiModule.api, "get").mockResolvedValue(page([1, 2]));

    expect(await apiModule.getAllPages("/cash")).toEqual([1, 2]);
    expect(get).toHaveBeenCalledTimes(1);
  });

  it("reads on past a capped first page until every row is loaded", async () => {
    const get = vi
      .spyOn(apiModule.api, "get")
      .mockResolvedValueOnce(page([1, 2], 5))
      .mockResolvedValueOnce(page([3, 4], 5))
      .mockResolvedValueOnce(page([5], 5));

    expect(await apiModule.getAllPages("/cash", { params: { currency: "CZK" } })).toEqual([1, 2, 3, 4, 5]);
    expect(get.mock.calls.map(([, config]) => config.params)).toEqual([
      { currency: "CZK" },
      { currency: "CZK", offset: 2 },
      { currency: "CZK", offset: 4 },
    ]);
  });

  it("stops when a page comes back empty instead of looping", async () => {
    const get = vi
      .spyOn(apiModule.api, "get")
      .mockResolvedValueOnce(page([1], 9))
      .mockResolvedValueOnce(page([], 9));

    expect(await apiModule.getAllPages("/cash")).toEqual([1]);
    expect(get).toHaveBeenCalledTimes(2);
  });

  it("never follows more than a bounded number of pages", async () => {
    const get = vi.spyOn(apiModule.api, "get").mockResolvedValue(page([1], 1_000_000));

    const rows = await apiModule.getAllPages("/cash");

    expect(get.mock.calls.length).toBeLessThanOrEqual(20);
    expect(rows.length).toBe(get.mock.calls.length);
  });

  it("leaves a non-array response alone", async () => {
    vi.spyOn(apiModule.api, "get").mockResolvedValue({ data: { ok: true }, headers: {} });

    expect(await apiModule.getAllPages("/x")).toEqual({ ok: true });
  });

  it("is what the capped list loaders use", async () => {
    const get = vi.spyOn(apiModule.api, "get").mockResolvedValue(page([], 0));

    await Promise.all([
      apiModule.fetchCash(),
      apiModule.fetchAllTradeNotes(),
      apiModule.fetchAlerts(),
      apiModule.fetchPortfolios(),
      apiModule.fetchWatchlists(),
      apiModule.fetchTransactions(),
    ]);

    expect(get.mock.calls.map(([url]) => url).sort()).toEqual(
      ["/alerts", "/cash", "/notes/all", "/portfolio/transactions", "/portfolios", "/watchlists"].sort(),
    );
  });
});
