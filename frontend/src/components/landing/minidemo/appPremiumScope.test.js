import { readFile } from "node:fs/promises";
import { describe, expect, it } from "vitest";
import { APP_PREMIUM_SCOPE } from "./appPremiumScope";
import { CLAY_TOKENS, NEU_TOKENS } from "../../../lib/themeTokens";
import { sourcePath } from "../../../test/sourcePath";

async function readSource(relative) {
  return readFile(sourcePath(new URL(relative, import.meta.url)), "utf-8");
}

// The warm (Premium/Clay) branch of applyAppearance(): everything between
// `if (warm) {` and its first `return;`.
async function warmBranch() {
  const source = await readSource("../../../App.jsx");
  const start = source.indexOf("if (warm) {");
  const end = source.indexOf("return;", start);
  expect(start).toBeGreaterThan(-1);
  expect(end).toBeGreaterThan(start);
  return source.slice(start, end);
}

// Premium's gain/loss are 3:1 non-text colors; the frame prints them as text.
const TEXT_SAFE_OVERRIDES = { "--gain": CLAY_TOKENS.gain, "--loss": CLAY_TOKENS.loss };

// The first `background-image` value of a rule that starts with `selector`.
function meshOf(css, selector) {
  const start = css.indexOf(selector);
  expect(start, selector).toBeGreaterThan(-1);
  const body = css.slice(start, css.indexOf("}", start));
  const match = /background-image:\s*([^;]+);/.exec(body);
  expect(match, selector).not.toBeNull();
  return match[1].replace(/\s+/g, " ").trim();
}

describe("APP_PREMIUM_SCOPE", () => {
  it("sets every variable the app sets for the warm look, with Premium's values", async () => {
    const branch = await warmBranch();
    const setters = [...branch.matchAll(/s\.setProperty\("(--[\w-]+)",\s*([^)]+)\)/g)].map(([, name, value]) => [name, value.trim()]);
    expect(setters.length).toBeGreaterThan(15);
    for (const [name, value] of setters) {
      expect(APP_PREMIUM_SCOPE, name).toHaveProperty([name]);
      const token = /^t\.(\w+)$/.exec(value)?.[1];
      if (token && !(name in TEXT_SAFE_OVERRIDES)) expect(APP_PREMIUM_SCOPE[name], name).toBe(NEU_TOKENS[token]);
    }
  });

  it("is Premium, not Clay, where the app's two warm looks differ", () => {
    expect(APP_PREMIUM_SCOPE["--surface-card"]).toBe(NEU_TOKENS.surfaceCard);
    expect(APP_PREMIUM_SCOPE["--surface-card"]).not.toBe(CLAY_TOKENS.surfaceCard);
    expect(APP_PREMIUM_SCOPE["--radius-card"]).toBe(NEU_TOKENS.radiusCard);
    expect(APP_PREMIUM_SCOPE["--glass-border-alpha"]).not.toBe("transparent");
    expect(APP_PREMIUM_SCOPE["--blur-card"]).toBe(NEU_TOKENS.blurCard);
  });

  it("covers the eight chart colors in order, from NEU_TOKENS", () => {
    for (let i = 1; i <= 8; i += 1) expect(APP_PREMIUM_SCOPE[`--chart-${i}`]).toBe(NEU_TOKENS.chart[i - 1]);
  });

  it("keeps gain and loss readable as text (the darkened variants)", () => {
    expect(APP_PREMIUM_SCOPE["--gain"]).toBe(TEXT_SAFE_OVERRIDES["--gain"]);
    expect(APP_PREMIUM_SCOPE["--loss"]).toBe(TEXT_SAFE_OVERRIDES["--loss"]);
  });

  it("uses the Premium light brand for the active sidebar tint, like the app", () => {
    expect(APP_PREMIUM_SCOPE["--sidebar-active"]).toBe(NEU_TOKENS.brandLight);
  });

  it("leaves the landing's own paper color out", () => {
    expect(Object.keys(APP_PREMIUM_SCOPE)).not.toContain("--landing-paper");
  });

  it("holds no hex color of its own in its source", async () => {
    const source = await readSource("./appPremiumScope.js");
    expect(source.match(/#[0-9a-fA-F]{3,8}\b/g)).toBeNull();
  });

  it("puts the same mesh gradient on the frame as the app puts on its body", async () => {
    const app = meshOf(await readSource("../../../index.css"), ".theme-premium body {");
    const frame = meshOf(await readSource("../../../pages/Welcome.css"), ".welcome-minidemo-app {");
    expect(frame).toBe(app);
  });
});
