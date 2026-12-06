import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { evaluateLegalReadiness, isSignupOpen, legalDocumentPaths } from "../../scripts/check-legal-ready.mjs";

const DRAFT = "# Terms\n\n> **DRAFT – DO NOT PUBLISH.**\n\nEffective: `[[TODO: date]]`\n\n## 1. Who\n\nText\n";
const FINAL = "# Terms\n\nEffective: 1 January 2027\n\n## 1. Who\n\nText\n";

describe("isSignupOpen", () => {
  it("is true only for the string true (any case, spaces tolerated)", () => {
    expect(isSignupOpen({ VITE_PUBLIC_SIGNUP: "true" })).toBe(true);
    expect(isSignupOpen({ VITE_PUBLIC_SIGNUP: " TRUE " })).toBe(true);
    for (const value of [undefined, "", "false", "1", "yes"]) expect(isSignupOpen({ VITE_PUBLIC_SIGNUP: value })).toBe(false);
    expect(isSignupOpen({})).toBe(false);
  });
});

describe("evaluateLegalReadiness", () => {
  const documents = [{ path: "docs/legal/a.md", text: DRAFT }, { path: "docs/legal/b.md", text: FINAL }];

  it("passes with one notice line while sign-up is closed, even with drafts", () => {
    const result = evaluateLegalReadiness({ env: {}, documents });
    expect(result).toMatchObject({ ok: true, skipped: true, findings: [] });
    expect(result.message.split("\n")).toHaveLength(1);
    expect(evaluateLegalReadiness({ env: { VITE_PUBLIC_SIGNUP: "false" }, documents }).ok).toBe(true);
  });

  it("fails with sign-up open and lists each file:line that is still a draft", () => {
    const result = evaluateLegalReadiness({ env: { VITE_PUBLIC_SIGNUP: "true" }, documents });
    expect(result.ok).toBe(false);
    expect(result.findings.map(({ path, line, kind }) => `${path}:${line}:${kind}`)).toEqual([
      "docs/legal/a.md:3:draft-header",
      "docs/legal/a.md:5:pending",
    ]);
    expect(result.message).toContain("docs/legal/a.md:3");
    expect(result.message).toContain("docs/legal/a.md:5");
    expect(result.message).not.toContain("b.md");
  });

  it("passes with sign-up open when every document is final", () => {
    const result = evaluateLegalReadiness({ env: { VITE_PUBLIC_SIGNUP: "true" }, documents: [{ path: "docs/legal/b.md", text: FINAL }] });
    expect(result).toMatchObject({ ok: true, skipped: false });
  });

  it("fails closed on a missing file or an empty document list", () => {
    const env = { VITE_PUBLIC_SIGNUP: "true" };
    expect(evaluateLegalReadiness({ env, documents: [{ path: "docs/legal/x.md", text: null }] }).ok).toBe(false);
    expect(evaluateLegalReadiness({ env, documents: [] }).ok).toBe(false);
  });
});

describe("legalDocumentPaths", () => {
  it("reads the six documents the public page bundles from Legal.jsx itself", () => {
    const pageFile = resolve(process.cwd(), "src/pages/Legal.jsx");
    const paths = legalDocumentPaths(readFileSync(pageFile, "utf8"), pageFile);
    expect(paths.map((path) => path.replaceAll("\\", "/").split("/docs/legal/")[1]).sort()).toEqual([
      "podminky-uzivani-cs.md",
      "privacy-policy-en.md",
      "security-cs.md",
      "security-en.md",
      "terms-of-service-en.md",
      "zasady-ochrany-osobnich-udaju-cs.md",
    ]);
  });
});
