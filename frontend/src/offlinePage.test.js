import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it, vi } from "vitest";
import { registerOfflineFallback } from "./lib/offlineFallback";

// public/offline.html and public/sw.js: the offline fallback (audit 146).
const publicDir = resolve(__dirname, "../public");
const read = (name) => readFileSync(resolve(publicDir, name), "utf8").replace(/\r\n/g, "\n");

describe("offline.html", () => {
  const html = read("offline.html");
  const withoutComments = html.replace(/<!--[\s\S]*?-->/g, "");

  it("is noindex, has a viewport and says so in Czech and English", () => {
    expect(html).toMatch(/<meta name="robots" content="[^"]*noindex/);
    expect(html).toMatch(/<meta name="viewport"/);
    expect(html).toContain("Jste offline");
    expect(html).toContain("You're offline");
  });

  it("loads nothing and runs nothing: it must work with no network, under the CSP", () => {
    expect(withoutComments).not.toMatch(/<script\b/i);
    expect(withoutComments).not.toMatch(/<link\b/i);
    expect(withoutComments).not.toMatch(/<(img|iframe|source|video|audio|embed|object)\b/i);
    expect(withoutComments).not.toMatch(/@import|url\((?!#)/i);
    const urls = withoutComments.match(/https?:\/\/[^\s"')<]+/g) ?? [];
    expect(urls.filter((url) => url !== "http://www.w3.org/2000/svg")).toEqual([]);
  });

  it("offers a retry link that reloads the address the visitor asked for", () => {
    expect(withoutComments).toMatch(/<a class="btn" href="">/);
  });
});

// Runs sw.js against a fake worker scope and returns its event handlers.
function loadWorker({ fetchImpl, cached = { offline: true } } = {}) {
  const handlers = {};
  const cache = { add: vi.fn().mockResolvedValue(undefined) };
  const caches = {
    open: vi.fn().mockResolvedValue(cache),
    keys: vi.fn().mockResolvedValue(["portfyl-offline-v0", "portfyl-offline-v1"]),
    delete: vi.fn().mockResolvedValue(true),
    match: vi.fn().mockResolvedValue(cached),
  };
  const self = {
    addEventListener: (type, handler) => { handlers[type] = handler; },
    skipWaiting: vi.fn().mockResolvedValue(undefined),
    clients: { claim: vi.fn().mockResolvedValue(undefined) },
  };
  class FakeRequest { constructor(url, init) { this.url = url; this.init = init; } }
  const Response = { error: () => "network-error" };
  new Function("self", "caches", "fetch", "Request", "Response", read("sw.js"))(self, caches, fetchImpl ?? vi.fn(), FakeRequest, Response);
  return { handlers, cache, caches, self };
}

const navigation = (accept = "text/html,application/xhtml+xml") => ({
  mode: "navigate",
  headers: { get: (name) => (name.toLowerCase() === "accept" ? accept : null) },
});
const dispatch = (handler, request) => {
  const event = { request, respondWith: vi.fn(), waitUntil: vi.fn() };
  handler(event);
  return event;
};

describe("sw.js", () => {
  it("caches only the offline page when it installs, and takes over at once", async () => {
    const { handlers, cache, self } = loadWorker();
    const event = dispatch(handlers.install);
    await event.waitUntil.mock.calls[0][0];
    expect(cache.add).toHaveBeenCalledTimes(1);
    expect(cache.add.mock.calls[0][0].url).toBe("/offline.html");
    expect(self.skipWaiting).toHaveBeenCalled();
  });

  it("drops caches of older versions when it activates", async () => {
    const { handlers, caches, self } = loadWorker();
    const event = dispatch(handlers.activate);
    await event.waitUntil.mock.calls[0][0];
    expect(caches.delete).toHaveBeenCalledTimes(1);
    expect(caches.delete).toHaveBeenCalledWith("portfyl-offline-v0");
    expect(self.clients.claim).toHaveBeenCalled();
  });

  it("answers a page navigation from the network while it is online", async () => {
    const response = { status: 200 };
    const fetchImpl = vi.fn().mockResolvedValue(response);
    const { handlers } = loadWorker({ fetchImpl });
    const request = navigation();
    const event = dispatch(handlers.fetch, request);
    expect(await event.respondWith.mock.calls[0][0]).toBe(response);
    expect(fetchImpl).toHaveBeenCalledWith(request);
  });

  it("shows the offline page when the network fails", async () => {
    const { handlers, caches } = loadWorker({ fetchImpl: vi.fn().mockRejectedValue(new TypeError("Failed to fetch")) });
    const event = dispatch(handlers.fetch, navigation());
    expect(await event.respondWith.mock.calls[0][0]).toEqual({ offline: true });
    expect(caches.match).toHaveBeenCalledWith("/offline.html");
  });

  it("fails like the browser would when the offline page was never cached", async () => {
    const { handlers } = loadWorker({ fetchImpl: vi.fn().mockRejectedValue(new TypeError("x")), cached: null });
    const event = dispatch(handlers.fetch, navigation());
    expect(await event.respondWith.mock.calls[0][0]).toBe("network-error");
  });

  it("leaves API calls, scripts and non-page navigations alone", () => {
    const { handlers } = loadWorker();
    for (const request of [
      { mode: "cors", headers: { get: () => "application/json" } },
      { mode: "no-cors", headers: { get: () => "image/webp,*/*" } },
      navigation("application/pdf"),
      navigation(""),
    ]) {
      expect(dispatch(handlers.fetch, request).respondWith).not.toHaveBeenCalled();
    }
  });
});

describe("registerOfflineFallback", () => {
  const fakes = (readyState = "complete") => {
    const register = vi.fn().mockResolvedValue({});
    return {
      register,
      nav: { serviceWorker: { register } },
      win: { document: { readyState }, addEventListener: vi.fn() },
    };
  };

  it("registers /sw.js at the root when enabled", () => {
    const { register, nav, win } = fakes();
    expect(registerOfflineFallback({ enabled: true, nav, win })).toBe(true);
    expect(register).toHaveBeenCalledWith("/sw.js", { scope: "/" });
  });

  it("waits for the load event while the page is still loading", () => {
    const { register, nav, win } = fakes("loading");
    registerOfflineFallback({ enabled: true, nav, win });
    expect(register).not.toHaveBeenCalled();
    win.addEventListener.mock.calls[0][1]();
    expect(register).toHaveBeenCalledTimes(1);
  });

  it("does nothing when disabled (local edition, dev) or unsupported", () => {
    const { register, nav, win } = fakes();
    expect(registerOfflineFallback({ enabled: false, nav, win })).toBe(false);
    expect(registerOfflineFallback({ enabled: true, nav: {}, win })).toBe(false);
    expect(register).not.toHaveBeenCalled();
  });

  it("is off in the test and local builds by default", () => {
    const { register, nav, win } = fakes();
    expect(registerOfflineFallback({ nav, win })).toBe(false);
    expect(register).not.toHaveBeenCalled();
  });

  it("swallows a failed registration", async () => {
    const register = vi.fn().mockRejectedValue(new Error("blocked"));
    const win = { document: { readyState: "complete" }, addEventListener: vi.fn() };
    expect(() => registerOfflineFallback({ enabled: true, nav: { serviceWorker: { register } }, win })).not.toThrow();
    await Promise.resolve();
  });
});
