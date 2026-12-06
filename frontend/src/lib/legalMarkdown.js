// A small Markdown reader for the legal texts in docs/legal/ (the public
// /terms and /privacy pages). It understands only what those files use:
// headings, paragraphs, "- " lists, pipe tables, block quotes, **bold**,
// *italic*, `code`, [links](url) and a trailing "\" hard line break. A code
// span holding a [[...]] marker becomes a "pending" node, so an unfinished
// placeholder is shown as pending instead of as raw syntax.

// The legal files link to each other by file name; on the site those
// become the public routes. Any other relative link points into the repo and
// is rendered as plain text.
const DOC_ROUTES = {
  "terms-of-service-en.md": "/terms?lang=en",
  "podminky-uzivani-cs.md": "/terms?lang=cs",
  "privacy-policy-en.md": "/privacy?lang=en",
  "zasady-ochrany-osobnich-udaju-cs.md": "/privacy?lang=cs",
  "security-en.md": "/security?lang=en",
  "security-cs.md": "/security?lang=cs",
};

const INLINE = /`([^`]+)`|\*\*(.+?)\*\*|\*([^*\s][^*]*)\*|\[([^\]]+)\]\(([^)\s]+)\)/;
const EXTERNAL = /^https?:\/\//;
const CODE_SPAN = /`([^`]+)`/g;

// A code span holding [[...]] is an unfinished placeholder. This is the one
// definition of that, shared by the renderer (parseInline) and the build guard
// (findPendingMarkers, used by scripts/check-legal-ready.mjs).
const isPendingCode = (code) => code.startsWith("[[") && code.endsWith("]]");

export function resolveLegalHref(href) {
  if (EXTERNAL.test(href) || href.startsWith("mailto:")) return href;
  return DOC_ROUTES[href] ?? null;
}

export function parseInline(text) {
  const nodes = [];
  let rest = text;
  while (rest) {
    const match = INLINE.exec(rest);
    if (!match) { nodes.push({ type: "text", value: rest }); break; }
    if (match.index) nodes.push({ type: "text", value: rest.slice(0, match.index) });
    const [whole, code, strong, em, linkText, href] = match;
    if (code !== undefined) {
      if (isPendingCode(code)) nodes.push({ type: "pending", value: code.slice(2, -2).trim() });
      else if (EXTERNAL.test(code)) nodes.push({ type: "link", href: code, children: [{ type: "text", value: code }] });
      else nodes.push({ type: "code", value: code });
    } else if (strong !== undefined) {
      nodes.push({ type: "strong", children: parseInline(strong) });
    } else if (em !== undefined) {
      nodes.push({ type: "em", children: parseInline(em) });
    } else {
      const target = resolveLegalHref(href);
      const children = parseInline(linkText);
      nodes.push(target ? { type: "link", href: target, children } : { type: "span", children });
    }
    rest = rest.slice(match.index + whole.length);
  }
  return nodes;
}

// Joins wrapped source lines into one inline run before parsing, because a
// code span or bold text may wrap across lines. A line ending in "\" keeps
// its break (CommonMark hard break), e.g. address blocks and the model form.
const HARD_BREAK = "\u0000";

function inlineLines(lines) {
  const text = lines
    .map((line, index) => (line.endsWith("\\") && index < lines.length - 1 ? `${line.slice(0, -1).trimEnd()}${HARD_BREAK}` : `${line} `))
    .join("")
    .replace(/\\$/, "")
    .trim();
  return restoreBreaks(parseInline(text));
}

function restoreBreaks(nodes) {
  return nodes.flatMap((node) => {
    if (node.children) return [{ ...node, children: restoreBreaks(node.children) }];
    if (node.type !== "text") return node.value ? [{ ...node, value: node.value.replaceAll(HARD_BREAK, " ") }] : [node];
    return node.value.split(HARD_BREAK).flatMap((part, index) => [
      ...(index ? [{ type: "break" }] : []),
      ...(part ? [{ type: "text", value: part }] : []),
    ]);
  });
}

const splitRow = (line) => line.trim().replace(/^\||\|$/g, "").split("|").map((cell) => parseInline(cell.trim()));
const isTableRule = (line) => /^\|?\s*:?-{3,}/.test(line.trim());
const startsTable = (lines, i) => lines[i].trim().startsWith("|") && isTableRule(lines[i + 1] ?? "");

export function slugifyHeading(text, index) {
  const ascii = text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const slug = ascii.replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return slug || `section-${index + 1}`;
}

export function parseLegalMarkdown(source) {
  const lines = source.replace(/\r\n?/g, "\n").split("\n");
  const blocks = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i += 1; continue; }

    const heading = /^(#{1,3})\s+(.*)$/.exec(line);
    if (heading) {
      const text = heading[2].trim();
      blocks.push({ type: "heading", level: heading[1].length, text, children: parseInline(text) });
      i += 1;
      continue;
    }

    if (line.startsWith(">")) {
      const quoted = [];
      while (i < lines.length && lines[i].startsWith(">")) quoted.push(lines[i++].replace(/^>\s?/, ""));
      blocks.push({ type: "quote", children: inlineLines(quoted) });
      continue;
    }

    if (startsTable(lines, i)) {
      const header = splitRow(line);
      const rows = [];
      i += 2;
      while (i < lines.length && lines[i].trim().startsWith("|")) rows.push(splitRow(lines[i++]));
      blocks.push({ type: "table", header, rows });
      continue;
    }

    if (/^\s*- /.test(line)) {
      const items = [];
      while (i < lines.length && lines[i].trim()) {
        if (/^\s*- /.test(lines[i])) items.push([lines[i].replace(/^\s*- /, "")]);
        else items[items.length - 1].push(lines[i].trim());
        i += 1;
      }
      blocks.push({ type: "list", items: items.map(inlineLines) });
      continue;
    }

    const paragraph = [];
    while (i < lines.length && lines[i].trim() && !/^(#{1,3}\s|>|\s*- )/.test(lines[i]) && !startsTable(lines, i)) {
      paragraph.push(lines[i].trim());
      i += 1;
    }
    blocks.push({ type: "paragraph", children: inlineLines(paragraph) });
  }
  return blocks;
}

// The page shows its own title and draft notice, so the document's H1 and
// the internal "DRAFT - DO NOT PUBLISH" quote right under it (which links
// into the repo) are lifted out of the body.
export function splitLegalDocument(source) {
  const blocks = parseLegalMarkdown(source);
  const titleIndex = blocks.findIndex((block) => block.type === "heading" && block.level === 1);
  const title = titleIndex >= 0 ? blocks[titleIndex].text : "";
  // A closing "## Related" section links the file into the repo's architecture
  // graph (Obsidian wikilinks). It is not legal text, so it never reaches the page.
  const relatedIndex = blocks.findIndex((block) => block.type === "heading" && block.level === 2 && block.text.trim() === "Related");
  const visible = relatedIndex >= 0 ? blocks.slice(0, relatedIndex) : blocks;
  const body = visible.filter((block, index) => index !== titleIndex && !(block.type === "quote" && index === titleIndex + 1));
  const used = new Set();
  const sections = [];
  body.forEach((block) => {
    if (block.type !== "heading" || block.level !== 2) return;
    let id = slugifyHeading(block.text, sections.length);
    while (used.has(id)) id = `${id}-${sections.length + 1}`;
    used.add(id);
    block.id = id;
    sections.push({ id, text: block.text.replace(/\*\*|`/g, "") });
  });
  return { title, blocks: body, sections, pendingCount: countPending(body) };
}

function countPending(nodes) {
  return nodes.reduce((total, node) => {
    if (node.type === "pending") return total + 1;
    const nested = [node.children, ...(node.items || []), node.header, ...(node.rows || [])]
      .filter(Boolean)
      .flatMap((group) => (Array.isArray(group[0]) ? group.flat() : group));
    return total + countPending(nested);
  }, 0);
}

// --- Draft detection for the build guard (scripts/check-legal-ready.mjs) ---

// Every pending marker in a raw document as { line, marker, text } (1-based
// line of the marker's opening backtick). Spans are matched per paragraph, the
// way the renderer sees them, so a marker wrapped across source lines is found
// once and an unpaired backtick cannot shift the pairing past a blank line.
export function findPendingMarkers(source) {
  const lines = source.replace(/\r\n?/g, "\n").split("\n");
  const found = [];
  let start = 0;
  while (start < lines.length) {
    if (!lines[start].trim()) { start += 1; continue; }
    let end = start;
    while (end < lines.length && lines[end].trim()) end += 1;
    const paragraph = lines.slice(start, end).join("\n");
    for (const match of paragraph.matchAll(CODE_SPAN)) {
      if (!isPendingCode(match[1])) continue;
      const line = start + 1 + (paragraph.slice(0, match.index).match(/\n/g)?.length ?? 0);
      found.push({ line, marker: match[1], text: match[1].slice(2, -2).trim() });
    }
    start = end;
  }
  return found;
}

// The documents state their draft status at the top, above the first "##"
// section: a "DRAFT - DO NOT PUBLISH" / "NÁVRH – NEZVEŘEJŇOVAT" quote and a
// "Version: 0.2 (draft)" / "Verze: 0.2 (návrh)" line. The page lifts that quote
// out of the body, so clearing the markers alone would not remove it.
const DRAFT_WORDING = /(?<![\p{L}])(?:draft|do not publish|návrh|nezveřejňovat)(?![\p{L}])/iu;

export function findDraftHeaders(source) {
  const lines = source.replace(/\r\n?/g, "\n").split("\n");
  const found = [];
  for (let index = 0; index < lines.length && !/^##\s/.test(lines[index]); index += 1) {
    if (DRAFT_WORDING.test(lines[index])) found.push({ line: index + 1, text: lines[index].trim() });
  }
  return found;
}

// Both kinds of draft marking, by line: [{ line, kind: "pending" | "draft-header", text }].
export function findLegalDraftIssues(source) {
  return [
    ...findPendingMarkers(source).map(({ line, marker }) => ({ line, kind: "pending", text: marker })),
    ...findDraftHeaders(source).map(({ line, text }) => ({ line, kind: "draft-header", text })),
  ].sort((a, b) => a.line - b.line);
}
