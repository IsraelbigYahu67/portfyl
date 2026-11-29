import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ShareYearCard from "./ShareYearCard";

const mocks = vi.hoisted(() => ({
  fetchPerformance: vi.fn(),
  capture: vi.fn(),
  svgToPngBlob: vi.fn(),
  downloadBlob: vi.fn(),
  canShareFile: vi.fn(),
  shareFile: vi.fn(),
}));

vi.mock("../../api", () => ({ fetchPerformance: mocks.fetchPerformance }));
vi.mock("../../analytics/AnalyticsProvider", () => ({
  useOptionalAnalytics: () => ({ capture: mocks.capture }),
}));
vi.mock("./cardImage", async (importOriginal) => ({
  ...(await importOriginal()),
  svgToPngBlob: mocks.svgToPngBlob,
  downloadBlob: mocks.downloadBlob,
  canShareFile: mocks.canShareFile,
  shareFile: mocks.shareFile,
}));

const HOLDINGS = [
  { ticker: "VWCE", weight: 40, market_value: 987654, current_price: 123.45 },
  { ticker: "AAPL", weight: 25, market_value: 555111, current_price: 211.9 },
];
const FORECAST = { months: [{ month: "Jan", entries: [{ status: "paid" }, { status: "paid" }, { status: "estimated" }] }] };
const SUMMARY = { total_value: 1234567 };

function renderCard(props = {}) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <ShareYearCard
        holdings={HOLDINGS}
        summary={SUMMARY}
        currency="CZK"
        dividendForecast={FORECAST}
        dividendsReceived={4321}
        {...props}
      />
    </QueryClientProvider>,
  );
}

const previewSvg = () => decodeURIComponent(screen.getByAltText("Preview of your year card").getAttribute("src").split(",")[1]);

async function openDialog() {
  fireEvent.click(screen.getByRole("button", { name: "Share your year" }));
  await screen.findByRole("dialog");
  await waitFor(() => expect(screen.getByRole("button", { name: "Download image" })).toBeEnabled());
}

describe("ShareYearCard", () => {
  beforeEach(() => {
    mocks.fetchPerformance.mockResolvedValue([{ pnl_pct: 3 }, { pnl_pct: 9.87 }]);
    mocks.svgToPngBlob.mockResolvedValue(new Blob(["png"], { type: "image/png" }));
    mocks.canShareFile.mockReturnValue(false);
  });
  afterEach(() => vi.clearAllMocks());

  it("renders nothing for a portfolio without holdings", () => {
    renderCard({ holdings: [] });
    expect(screen.queryByRole("button", { name: "Share your year" })).toBeNull();
  });

  it("requests the year-to-date performance only once the dialog opens", async () => {
    renderCard();
    expect(mocks.fetchPerformance).not.toHaveBeenCalled();
    await openDialog();
    expect(mocks.fetchPerformance).toHaveBeenCalledWith("CZK", "ytd");
  });

  it("previews percentages and weights by default, with the amounts switch off", async () => {
    renderCard();
    await openDialog();
    expect(screen.getByRole("switch", { name: "Show amounts" })).toHaveAttribute("aria-checked", "false");
    const svg = previewSvg();
    for (const expected of ["+9.9%", "VWCE", "40.0%", "AAPL", ">2<"]) expect(svg).toContain(expected);
    expect(svg).not.toContain("Portfolio value");
    expect(svg).not.toMatch(/Kč|987654|123\.45/);
  });

  it("adds the amounts only after the opt-in", async () => {
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("switch", { name: "Show amounts" }));
    expect(screen.getByRole("switch", { name: "Show amounts" })).toHaveAttribute("aria-checked", "true");
    expect(previewSvg()).toContain("Portfolio value");
    expect(previewSvg()).toContain("Dividends received");
  });

  it("downloads the PNG and records the event with flags only", async () => {
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("button", { name: "Download image" }));
    await waitFor(() => expect(mocks.downloadBlob).toHaveBeenCalledTimes(1));
    expect(mocks.svgToPngBlob).toHaveBeenCalledWith(expect.stringContaining("<svg"), { width: 1080, height: 1350 });
    expect(mocks.downloadBlob.mock.calls[0][1]).toBe(`portfyl-year-${new Date().getFullYear()}.png`);
    expect(mocks.capture).toHaveBeenCalledWith("share_card_created", { kind: "year", with_amounts: false });
  });

  it("reports with_amounts true once amounts are switched on", async () => {
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("switch", { name: "Show amounts" }));
    fireEvent.click(screen.getByRole("button", { name: "Download image" }));
    await waitFor(() => expect(mocks.capture).toHaveBeenCalledWith("share_card_created", { kind: "year", with_amounts: true }));
  });

  it("shows an error and records nothing when the picture cannot be made", async () => {
    mocks.svgToPngBlob.mockRejectedValue(new Error("no canvas"));
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("button", { name: "Download image" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Couldn't create the image. Please try again.");
    expect(mocks.downloadBlob).not.toHaveBeenCalled();
    expect(mocks.capture).not.toHaveBeenCalled();
    // The button is usable again for a retry.
    expect(screen.getByRole("button", { name: "Download image" })).toBeEnabled();
  });

  it("offers Share only where the browser can share files", async () => {
    renderCard();
    await openDialog();
    expect(screen.queryByRole("button", { name: "Share" })).toBeNull();
  });

  it("shares through the system sheet where available", async () => {
    mocks.canShareFile.mockReturnValue(true);
    mocks.shareFile.mockResolvedValue("shared");
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("button", { name: "Share" }));
    await waitFor(() => expect(mocks.shareFile).toHaveBeenCalledTimes(1));
    const [file, options] = mocks.shareFile.mock.calls[0];
    expect(file.type).toBe("image/png");
    expect(options.url).toBe(`https://portfyl.com/?utm_source=share&utm_medium=card&utm_campaign=year-${new Date().getFullYear()}`);
    await waitFor(() => expect(mocks.capture).toHaveBeenCalledWith("share_card_created", { kind: "year", with_amounts: false }));
  });

  it("does not count a closed share sheet as a created card", async () => {
    mocks.canShareFile.mockReturnValue(true);
    mocks.shareFile.mockResolvedValue("cancelled");
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("button", { name: "Share" }));
    await waitFor(() => expect(mocks.shareFile).toHaveBeenCalled());
    expect(mocks.capture).not.toHaveBeenCalled();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("closes with the Close button and Escape", async () => {
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    await openDialog();
    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("writes no cookie and no browser storage", async () => {
    const cookie = vi.spyOn(document, "cookie", "set");
    const storage = vi.spyOn(Storage.prototype, "setItem");
    renderCard();
    await openDialog();
    fireEvent.click(screen.getByRole("switch", { name: "Show amounts" }));
    fireEvent.click(screen.getByRole("button", { name: "Download image" }));
    await waitFor(() => expect(mocks.downloadBlob).toHaveBeenCalled());
    expect(cookie).not.toHaveBeenCalled();
    expect(storage).not.toHaveBeenCalled();
    cookie.mockRestore();
    storage.mockRestore();
  });

  it("still opens and previews when the year return is unavailable", async () => {
    mocks.fetchPerformance.mockRejectedValue(new Error("boom"));
    renderCard({ dividendForecast: null });
    await openDialog();
    expect(previewSvg()).toContain(">—<");
    expect(previewSvg()).not.toContain("Dividend payouts");
  });
});
