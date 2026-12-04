import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { contrastRatio } from "../lib/contrast";

// The outage page is served by Cloudflare / the proxy Worker while our own
// backend is down, so it must be fully self-contained. See "Outage page" in
// deploy/cloudrun.md.
const dir = resolve(__dirname, "../../public/errors");
// Line endings normalised: a Windows checkout has CRLF.
const read = (name) => readFileSync(resolve(dir, name), "utf8").replace(/\r\n/g, "\n");

const VARIANT_COMMENT = /^ {2}VARIANT:.*\n/m;
const TOKEN_BLOCK = /^ {2}<details class="tech">.*<\/details>\n/m;

describe.each(["outage.html", "outage-cloudflare.html"])("%s", (name) => {
  const html = read(name);

  it("is noindex, has <head>, a viewport and a Czech and an English text", () => {
    expect(html).toMatch(/<meta name="robots" content="[^"]*noindex/);
    expect(html).toMatch(/<head>[\s\S]*<\/head>/);
    expect(html).toMatch(/<meta name="viewport"/);
    expect(html).toContain("Portfyl je dočasně nedostupný");
    expect(html).toContain("Portfyl is temporarily unavailable");
    expect(html).toContain("mailto:support@portfyl.com");
  });

  it("loads nothing from anywhere else", () => {
    const withoutComments = html.replace(/<!--[\s\S]*?-->/g, "");
    expect(withoutComments).not.toMatch(/<link\b/i);
    expect(withoutComments).not.toMatch(/<script\b[^>]*\bsrc=/i);
    expect(withoutComments).not.toMatch(/<(img|iframe|source|video|audio|embed|object)\b/i);
    expect(withoutComments).not.toMatch(/@import|url\((?!#)/i);
    // The only URLs allowed are the SVG namespace; the mail link is mailto:.
    const urls = withoutComments.match(/https?:\/\/[^\s"')<]+/g) ?? [];
    expect(urls.filter((u) => u !== "http://www.w3.org/2000/svg")).toEqual([]);
  });

  it("fits a Cloudflare inline custom error response (10 KB)", () => {
    expect(Buffer.byteLength(html, "utf8")).toBeLessThan(10 * 1024);
  });

  it("keeps AA contrast for body text and the button", () => {
    const get = (token) => html.match(new RegExp(`--${token}: *(#[0-9A-Fa-f]{6})`))[1];
    expect(contrastRatio(get("ink"), get("card"))).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(get("muted"), get("card"))).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(get("card"), get("brand"))).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(get("card"), get("brand-hover"))).toBeGreaterThanOrEqual(4.5);
  });

  it("has a 44px retry button and respects reduced motion", () => {
    expect(html).toMatch(/min-height:\s*44px/);
    expect(html).toContain("prefers-reduced-motion");
  });
});

describe("Cloudflare Error Page variant", () => {
  const plain = read("outage.html");
  const variant = read("outage-cloudflare.html");

  it("has the required 500s token exactly once and the plain page has none", () => {
    expect(variant.match(/::CLOUDFLARE_ERROR_500S_BOX::/g)).toHaveLength(1);
    expect(plain).not.toMatch(/::[A-Z_0-9]+::/);
  });

  it("is the plain page plus the token block and nothing else", () => {
    expect(variant.replace(VARIANT_COMMENT, "").replace(TOKEN_BLOCK, "")).toBe(plain);
  });
});
