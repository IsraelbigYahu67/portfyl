import { afterEach, describe, expect, it } from "vitest";
import { syncThemeColor } from "./themeColor";

const meta = () => document.head.querySelector('meta[name="theme-color"]');

afterEach(() => {
  meta()?.remove();
  document.documentElement.removeAttribute("style");
});

describe("syncThemeColor", () => {
  it("copies the page background token into the theme-color meta tag", () => {
    document.head.insertAdjacentHTML("beforeend", '<meta name="theme-color" content="#F3E8DA" />');
    document.documentElement.style.setProperty("--bg", "#020617");
    syncThemeColor();
    expect(meta().getAttribute("content")).toBe("#020617");
  });

  it("does nothing when the token or the tag is missing", () => {
    expect(() => syncThemeColor()).not.toThrow();
    expect(meta()).toBeNull();
    document.head.insertAdjacentHTML("beforeend", '<meta name="theme-color" content="#F3E8DA" />');
    syncThemeColor();
    expect(meta().getAttribute("content")).toBe("#F3E8DA");
  });
});
