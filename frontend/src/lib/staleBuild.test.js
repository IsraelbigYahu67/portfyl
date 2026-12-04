import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { isStaleBuildError, reloadOnceForNewVersion, RELOAD_WINDOW_MS } from "./staleBuild";

describe("isStaleBuildError", () => {
  it.each([
    "Failed to fetch dynamically imported module: https://app.portfyl.com/assets/Dashboard-abc.js",
    "error loading dynamically imported module: https://x/assets/a.js",
    "Importing a module script failed.",
    "Unable to preload CSS for /assets/Foo-123.css",
  ])("recognises %s", (message) => {
    expect(isStaleBuildError(new TypeError(message))).toBe(true);
  });

  it("recognises ChunkLoadError and a vite:preloadError payload", () => {
    const chunk = new Error("boom");
    chunk.name = "ChunkLoadError";
    expect(isStaleBuildError(chunk)).toBe(true);
    expect(isStaleBuildError({ payload: new Error("Unable to preload CSS for /a.css") })).toBe(true);
  });

  it("ignores ordinary errors and empty values", () => {
    expect(isStaleBuildError(new Error("Cannot read properties of undefined"))).toBe(false);
    expect(isStaleBuildError(null)).toBe(false);
    expect(isStaleBuildError(undefined)).toBe(false);
  });
});

describe("reloadOnceForNewVersion", () => {
  let reload;
  const realLocation = window.location;
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-03T10:00:00Z"));
    window.sessionStorage.clear();
    reload = vi.fn();
    Object.defineProperty(window, "location", { configurable: true, value: { ...realLocation, reload } });
  });
  afterEach(() => {
    Object.defineProperty(window, "location", { configurable: true, value: realLocation });
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("reloads the first time and refuses within the window", () => {
    expect(reloadOnceForNewVersion()).toBe(true);
    expect(reload).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(RELOAD_WINDOW_MS - 1000);
    expect(reloadOnceForNewVersion()).toBe(false);
    expect(reload).toHaveBeenCalledTimes(1);
  });

  it("reloads again once the window has passed", () => {
    expect(reloadOnceForNewVersion()).toBe(true);
    vi.advanceTimersByTime(RELOAD_WINDOW_MS + 1);
    expect(reloadOnceForNewVersion()).toBe(true);
    expect(reload).toHaveBeenCalledTimes(2);
  });

  it("does not reload (and does not throw) when sessionStorage is unavailable", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("denied"); });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("denied"); });
    expect(reloadOnceForNewVersion()).toBe(false);
    expect(reload).not.toHaveBeenCalled();
  });
});
