import { readFile } from "node:fs/promises";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { sourcePath } from "./test/sourcePath";
import { suggestedLanguage } from "./pages/Welcome";
import { LANGUAGE_KEY } from "./pages/welcomeCopy";

// The production CSP (backend/security_headers.py) has no 'unsafe-inline' in
// script-src, so the pre-paint theme snippet must live in a same-origin file.

// See test/sourcePath.js for how the asset URL becomes a filesystem path.
async function readSource(relativePath) {
  return readFile(sourcePath(new URL(relativePath, import.meta.url)), "utf-8");
}

function parseIndexHtml(html) {
  return new DOMParser().parseFromString(html, "text/html");
}

describe("index.html", () => {
  it("has no inline scripts the CSP would block", async () => {
    const doc = parseIndexHtml(await readSource("../index.html"));
    const inline = [...doc.querySelectorAll("script")].filter((s) => !s.hasAttribute("src"));
    expect(inline).toEqual([]);
  });

  it("declares the home-screen icon, manifest and theme color before the theme script", async () => {
    const doc = parseIndexHtml(await readSource("../index.html"));
    const order = (selector) => [...doc.head.children].indexOf(doc.head.querySelector(selector));
    expect(doc.head.querySelector('link[rel="apple-touch-icon"]').getAttribute("href")).toBe("/apple-touch-icon.png");
    expect(doc.head.querySelector('link[rel="manifest"]').getAttribute("href")).toBe("/manifest.webmanifest");
    expect(doc.head.querySelector('meta[name="theme-color"]')).not.toBeNull();
    // theme-init.js swaps the theme-color for dark, so the tag must exist first.
    expect(order('meta[name="theme-color"]')).toBeLessThan(order('script[src="/theme-init.js"]'));
  });

  it("loads theme-init.js synchronously in <head>, before the app module", async () => {
    const doc = parseIndexHtml(await readSource("../index.html"));
    const themeInit = doc.head.querySelector('script[src="/theme-init.js"]');
    expect(themeInit).not.toBeNull();
    for (const attr of ["type", "async", "defer"]) {
      expect(themeInit.hasAttribute(attr)).toBe(false);
    }
    const scripts = [...doc.querySelectorAll("script")];
    const appModule = doc.querySelector('script[type="module"]');
    expect(scripts.indexOf(themeInit)).toBeLessThan(scripts.indexOf(appModule));
  });
});

describe("theme-init.js", () => {
  let code;
  let prefersDark;

  beforeEach(async () => {
    code = await readSource("../public/theme-init.js");
    prefersDark = false;
    vi.stubGlobal("matchMedia", (query) => ({
      matches: query === "(prefers-color-scheme: dark)" && prefersDark,
    }));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.clear();
    const el = document.documentElement;
    el.classList.remove("dark");
    el.removeAttribute("style");
  });

  const run = () => new Function(code)();
  const isDark = () => document.documentElement.classList.contains("dark");

  it("applies dark for a saved sb_theme=dark", () => {
    localStorage.setItem("sb_theme", "dark");
    run();
    expect(isDark()).toBe(true);
    expect(document.documentElement.style.getPropertyValue("--bg")).toBe("#020617");
  });

  it("paints the browser bar dark too", () => {
    document.head.insertAdjacentHTML("beforeend", '<meta name="theme-color" content="#F3E8DA" />');
    try {
      localStorage.setItem("sb_theme", "dark");
      run();
      expect(document.head.querySelector('meta[name="theme-color"]').getAttribute("content")).toBe("#020617");
    } finally {
      document.head.querySelector('meta[name="theme-color"]').remove();
    }
  });

  it("stays light for a saved sb_theme=light even if the OS prefers dark", () => {
    prefersDark = true;
    localStorage.setItem("sb_theme", "light");
    run();
    expect(isDark()).toBe(false);
  });

  it("follows the OS preference when nothing is saved", () => {
    prefersDark = true;
    run();
    expect(isDark()).toBe(true);
  });

  it("does not throw when storage is unavailable", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    try {
      expect(run).not.toThrow();
      expect(isDark()).toBe(false);
    } finally {
      vi.restoreAllMocks();
    }
  });
});

// theme-init.js flags `data-language-offer` on <html> before first paint so the
// landing page can reserve room for the language bar (see Welcome.css). The
// flag must agree with suggestedLanguage(), which decides whether the bar shows.
describe("theme-init.js language offer flag", () => {
  let code;
  const flagged = () => document.documentElement.hasAttribute("data-language-offer");
  const run = () => new Function(code)();

  beforeEach(async () => {
    code = await readSource("../public/theme-init.js");
    vi.stubGlobal("matchMedia", () => ({ matches: false }));
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    localStorage.clear();
    sessionStorage.clear();
    window.history.replaceState(null, "", "/");
    document.documentElement.removeAttribute("data-language-offer");
    document.documentElement.lang = "en";
  });

  function visit(path, pageLanguage, { saved = null, languages = [], dismissed = false } = {}) {
    window.history.replaceState(null, "", path);
    document.documentElement.lang = pageLanguage;
    vi.spyOn(window.navigator, "languages", "get").mockReturnValue(languages);
    vi.spyOn(window.navigator, "language", "get").mockReturnValue(languages[0] ?? "");
    if (saved) localStorage.setItem(LANGUAGE_KEY, saved);
    if (dismissed) sessionStorage.setItem("portfyl_landing_suggestion_dismissed", "1");
    run();
  }

  it.each([
    ["/", "cs", { languages: ["de-DE"] }],
    ["/", "cs", { languages: ["sk-SK"] }],
    ["/", "cs", { languages: ["fr-FR"] }],
    ["/en/", "en", { languages: ["en-US"] }],
    ["/en/", "en", { languages: ["cs-CZ", "cs"] }],
    ["/de/", "de", { saved: "cs", languages: ["de-DE"] }],
    ["/", "cs", { saved: "cs", languages: ["en-US"] }],
    ["/", "cs", { languages: [] }],
    ["/de/", "de", { languages: ["en-US"], dismissed: true }],
  ])("on %s (%s) with %o matches suggestedLanguage", (path, pageLanguage, options) => {
    visit(path, pageLanguage, options);
    const expected = options.dismissed
      ? null
      : suggestedLanguage(pageLanguage, { saved: options.saved ?? null, browserLanguages: options.languages });
    expect(flagged()).toBe(Boolean(expected));
  });

  it("stays off outside the landing pages", () => {
    visit("/dashboard", "en", { languages: ["cs-CZ"] });
    expect(flagged()).toBe(false);
  });
});
