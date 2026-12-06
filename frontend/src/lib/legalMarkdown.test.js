import { findDraftHeaders, findLegalDraftIssues, findPendingMarkers, parseInline, parseLegalMarkdown, splitLegalDocument } from "./legalMarkdown";
import termsCs from "../../../docs/legal/podminky-uzivani-cs.md?raw";
import termsEn from "../../../docs/legal/terms-of-service-en.md?raw";
import privacyCs from "../../../docs/legal/zasady-ochrany-osobnich-udaju-cs.md?raw";
import privacyEn from "../../../docs/legal/privacy-policy-en.md?raw";
import securityCs from "../../../docs/legal/security-cs.md?raw";
import securityEn from "../../../docs/legal/security-en.md?raw";

describe("parseInline", () => {
  it("turns [[...]] code spans into pending nodes and keeps other code", () => {
    expect(parseInline("Date: `[[TODO: publication date]]` at `portfyl.com`")).toEqual([
      { type: "text", value: "Date: " },
      { type: "pending", value: "TODO: publication date" },
      { type: "text", value: " at " },
      { type: "code", value: "portfyl.com" },
    ]);
  });

  it("maps sibling legal files to public routes and drops repo-internal links", () => {
    const [toPrivacy] = parseInline("[Privacy Policy](privacy-policy-en.md)");
    expect(toPrivacy).toMatchObject({ type: "link", href: "/privacy?lang=en" });
    const [internal] = parseInline("[notes](poznamky-pro-pravnika.md)");
    expect(internal).toEqual({ type: "span", children: [{ type: "text", value: "notes" }] });
  });

  it("links bare URLs in code spans and nests bold and italic", () => {
    expect(parseInline("`https://uoou.gov.cz`")[0]).toMatchObject({ type: "link", href: "https://uoou.gov.cz" });
    expect(parseInline("„**Služba**“ *(note)*")).toEqual([
      { type: "text", value: "„" },
      { type: "strong", children: [{ type: "text", value: "Služba" }] },
      { type: "text", value: "“ " },
      { type: "em", children: [{ type: "text", value: "(note)" }] },
    ]);
  });
});

describe("parseLegalMarkdown", () => {
  it("reads headings, wrapped paragraphs, hard breaks, lists and tables", () => {
    const blocks = parseLegalMarkdown([
      "## 1. Who", "", "Line one wraps", "onto two.", "", "Name: x \\", "Date: y", "",
      "- first", "  continued", "- second", "",
      "| A | B |", "|---|---|", "| **a** | `[[TODO]]` |",
    ].join("\r\n"));
    expect(blocks.map((block) => block.type)).toEqual(["heading", "paragraph", "paragraph", "list", "table"]);
    expect(blocks[1].children).toEqual([{ type: "text", value: "Line one wraps onto two." }]);
    expect(blocks[2].children).toEqual([{ type: "text", value: "Name: x" }, { type: "break" }, { type: "text", value: "Date: y" }]);
    expect(blocks[3].items[0]).toEqual([{ type: "text", value: "first continued" }]);
    expect(blocks[4].rows[0][1]).toEqual([{ type: "pending", value: "TODO" }]);
  });

  it("parses code spans and bold text that wrap across source lines", () => {
    const [paragraph] = parseLegalMarkdown("Seller `[[TODO: exact name\nof the entity]]` and **bold\ntext**.");
    expect(paragraph.children).toEqual([
      { type: "text", value: "Seller " },
      { type: "pending", value: "TODO: exact name of the entity" },
      { type: "text", value: " and " },
      { type: "strong", children: [{ type: "text", value: "bold text" }] },
      { type: "text", value: "." },
    ]);
  });
});

describe("splitLegalDocument", () => {
  it("lifts the title and the internal draft quote out and indexes sections", () => {
    const doc = splitLegalDocument("# Title\n\n> **DRAFT** see [x](../compliance/a.md)\n\nIntro `[[TODO: a]]`\n\n## 1. Kdo službu provozuje\n\nText\n");
    expect(doc.title).toBe("Title");
    expect(doc.blocks.some((block) => block.type === "quote")).toBe(false);
    expect(doc.sections).toEqual([{ id: "1-kdo-sluzbu-provozuje", text: "1. Kdo službu provozuje" }]);
    expect(doc.pendingCount).toBe(1);
  });

  it("drops the closing Related section that only serves the architecture graph", () => {
    const doc = splitLegalDocument("# Title\n\n## 1. Kdo službu provozuje\n\nText\n\n## Related\n\n- Hub: [[Portfyl]]\n");
    expect(doc.sections).toEqual([{ id: "1-kdo-sluzbu-provozuje", text: "1. Kdo službu provozuje" }]);
    expect(JSON.stringify(doc.blocks)).not.toMatch(/Related|\[\[/);
  });
});

describe("findPendingMarkers", () => {
  it("returns each [[...]] code span with its 1-based line", () => {
    const source = "# T\n\nEffective: `[[TODO: date]]`\n\ntext `code` and `[[DECIDE: x]]`\n";
    expect(findPendingMarkers(source)).toEqual([
      { line: 3, marker: "[[TODO: date]]", text: "TODO: date" },
      { line: 5, marker: "[[DECIDE: x]]", text: "DECIDE: x" },
    ]);
  });

  it("finds a marker wrapped across source lines and handles CRLF", () => {
    const source = "# T\r\n\r\nfirst line\r\nthen `[[TODO:\r\nwrapped]]` here\r\n";
    expect(findPendingMarkers(source)).toEqual([{ line: 4, marker: "[[TODO:\nwrapped]]", text: "TODO:\nwrapped" }]);
  });

  it("passes clean text, plain code, bare wikilinks and unpaired backticks past a blank line", () => {
    expect(findPendingMarkers("# T\n\nUse `portfyl.com` and [[Portfyl]] here.\n\nstray ` backtick\n\nok\n")).toEqual([]);
    expect(findPendingMarkers("")).toEqual([]);
  });

  it("agrees with the renderer: every marker the page shows as pending is found", () => {
    for (const source of [termsCs, termsEn, privacyCs, privacyEn, securityCs, securityEn]) {
      expect(findPendingMarkers(source).length).toBeGreaterThanOrEqual(splitLegalDocument(source).pendingCount);
    }
  });
});

describe("findDraftHeaders", () => {
  it("flags draft wording above the first section, in both languages", () => {
    const cs = "# Podmínky\n\n> **NÁVRH – NEZVEŘEJŇOVAT.** Text čeká.\n\nVerze: 0.2 (návrh)\n\n## 1. Kdo\n";
    expect(findDraftHeaders(cs).map(({ line }) => line)).toEqual([3, 5]);
    const en = "# Terms\n\n> **DRAFT – DO NOT PUBLISH.**\n\nVersion: 0.2 (draft)\n\n## 1. Who\n";
    expect(findDraftHeaders(en).map(({ line }) => line)).toEqual([3, 5]);
  });

  it("ignores the same words in the body and inside longer words", () => {
    expect(findDraftHeaders("# T\n\nVersion: 1.0\n\n## 1. A\n\nThis draft law and the návrh of a lawyer\n")).toEqual([]);
    expect(findDraftHeaders("# Drafting notes\n\nUndrafted návrhy\n")).toEqual([]);
  });
});

describe("findLegalDraftIssues", () => {
  it("merges both kinds in line order", () => {
    const source = "# T\n\n> **DRAFT.** fill `[[TODO]]`\n\n## 1. A\n\n`[[LAWYER: x]]`\n";
    expect(findLegalDraftIssues(source)).toEqual([
      { line: 3, kind: "pending", text: "[[TODO]]" },
      { line: 3, kind: "draft-header", text: "> **DRAFT.** fill `[[TODO]]`" },
      { line: 7, kind: "pending", text: "[[LAWYER: x]]" },
    ]);
  });

  // Delete this test the day the lawyer's final texts land: it pins today's
  // state (the terms and privacy files are drafts, the security pages are not).
  it("detects the current docs/legal terms and privacy files as drafts", () => {
    for (const source of [termsCs, termsEn, privacyCs, privacyEn]) {
      const issues = findLegalDraftIssues(source);
      expect(issues.some(({ kind }) => kind === "pending")).toBe(true);
      expect(issues.some(({ kind }) => kind === "draft-header")).toBe(true);
    }
    for (const source of [securityCs, securityEn]) expect(findLegalDraftIssues(source)).toEqual([]);
  });
});
