import { render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import AnalyticsProvider from "./AnalyticsProvider";
import { createMemoryAdapter } from "./analyticsClient";
import { startWebVitals } from "./webVitals";
import WebVitalsReporter from "./WebVitalsReporter";

function fakeVitals() {
  const callbacks = {};
  const lib = {};
  for (const name of ["onLCP", "onINP", "onCLS", "onFCP", "onTTFB"]) lib[name] = vi.fn((callback) => { callbacks[name] = callback; });
  return { lib, callbacks, load: vi.fn().mockResolvedValue(lib) };
}

describe("startWebVitals", () => {
  it("registers all five metrics and reports each as a web_vital event", async () => {
    const { lib, callbacks, load } = fakeVitals();
    const capture = vi.fn();
    await startWebVitals({ capture, page: "landing", load });
    for (const name of Object.keys(lib)) expect(lib[name]).toHaveBeenCalledTimes(1);
    callbacks.onLCP({ name: "LCP", value: 2100, rating: "good", id: "v5-1", delta: 2100, navigationType: "navigate" });
    expect(capture).toHaveBeenCalledWith("web_vital", { metric: "LCP", value: 2100, rating: "good", page: "landing" });
  });
});

describe("WebVitalsReporter", () => {
  const adapterWith = (adapter) => () => adapter;

  it("measures nothing before the visitor decides", () => {
    const { load } = fakeVitals();
    render(<AnalyticsProvider initialConsent="pending"><WebVitalsReporter page="app" load={load} /></AnalyticsProvider>);
    expect(load).not.toHaveBeenCalled();
  });

  it("measures nothing after analytics was rejected", () => {
    const { load } = fakeVitals();
    render(<AnalyticsProvider initialConsent="rejected"><WebVitalsReporter page="app" load={load} /></AnalyticsProvider>);
    expect(load).not.toHaveBeenCalled();
  });

  it("starts once after consent and sends the metrics through the analytics adapter", async () => {
    const { callbacks, load } = fakeVitals();
    const adapter = createMemoryAdapter();
    const { rerender } = render(
      <AnalyticsProvider initialConsent="accepted" adapterFactory={adapterWith(adapter)}>
        <WebVitalsReporter page="content" load={load} />
      </AnalyticsProvider>,
    );
    await waitFor(() => expect(load).toHaveBeenCalledTimes(1));
    rerender(
      <AnalyticsProvider initialConsent="accepted" adapterFactory={adapterWith(adapter)}>
        <WebVitalsReporter page="content" load={load} />
      </AnalyticsProvider>,
    );
    expect(load).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(callbacks.onINP).toBeTypeOf("function"));
    callbacks.onINP({ name: "INP", value: 96.4, rating: "good" });
    await waitFor(() => expect(adapter.events).toContainEqual(["web_vital", { metric: "INP", value: 96.4, rating: "good", page: "content" }]));
  });

  it("survives a failing import", async () => {
    const load = vi.fn().mockRejectedValue(new Error("chunk blocked"));
    render(<AnalyticsProvider initialConsent="accepted" adapterFactory={() => createMemoryAdapter()}><WebVitalsReporter page="app" load={load} /></AnalyticsProvider>);
    await waitFor(() => expect(load).toHaveBeenCalled());
  });
});
