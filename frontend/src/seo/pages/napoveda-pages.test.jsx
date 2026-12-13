// The Czech help articles (growth plan G2, W1-b). They are registered in
// CONTENT_PAGES (index.js), but this test imports each metadata module and body
// itself (the index page /napoveda/ is not an article and is left out by the
// `napoveda-*` globs) and checks them against the same contract the registry
// enforces (src/seo/contentPages.js) plus the editorial rules of the plan.
import { renderToStaticMarkup } from "react-dom/server";
import { render, screen } from "@testing-library/react";
import ContentPage, { formatUpdated } from "../../pages/content/ContentPage";
import AnalyticsProvider from "../../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../../analytics/analyticsClient";
import { languagePathsFor, normalizeContentPages } from "../contentPages";
import { CONTENT_PAGES } from "./index";

const META = import.meta.glob("./napoveda-*.js", { eager: true, import: "default" });
const BODIES = import.meta.glob("../../pages/content/bodies/napoveda-*.jsx", { eager: true, import: "default" });
const BODY_SOURCES = import.meta.glob("../../pages/content/bodies/napoveda-*.jsx", { eager: true, query: "?raw", import: "default" });

const pages = Object.values(META);
const normalized = normalizeContentPages(pages);
const bodyFor = (page) => BODIES[`../../pages/content/bodies/${page.body}.jsx`];
const sourceFor = (page) => BODY_SOURCES[`../../pages/content/bodies/${page.body}.jsx`];

// The only internal link that may point outside the help articles: the Trading 212
// export guide of SEO plan S8. Its path is one constant in article 2, null until that
// page is registered (a placeholder path answered 404 in production on 2026-12-13).
const S8_GUIDE_PATH = /const T212_EXPORT_GUIDE_PATH = (?:null|"([^"]+)");/.exec(
  BODY_SOURCES["../../pages/content/bodies/napoveda-import-csv-nahled-a-vraceni.jsx"],
)?.[1] ?? null;

function renderPage(page) {
  const Body = bodyFor(page);
  const adapter = createMemoryAdapter();
  return render(
    <AnalyticsProvider initialConsent="pending" adapterFactory={() => adapter}>
      <ContentPage page={page} languagePaths={languagePathsFor(page, normalized)} signupOpen={false}><Body /></ContentPage>
    </AnalyticsProvider>,
  );
}

it("has the seven articles of the first set, each with a body file", () => {
  expect(normalized).toHaveLength(7);
  for (const page of normalized) expect(bodyFor(page), page.path).toBeTypeOf("function");
  expect(Object.keys(BODIES)).toHaveLength(7);
});

it("passes the content-page contract: unique Czech paths under /napoveda/, unique titles and descriptions", () => {
  expect(() => normalizeContentPages(pages)).not.toThrow();
  for (const page of normalized) {
    expect(page.path, page.path).toMatch(/^\/napoveda\/[a-z0-9-]+\/$/);
    expect(page.language).toBe("cs");
    expect(page.body).toBe(`napoveda-${page.path.split("/")[2]}`);
    expect(page.noindex).toBe(false);
  }
  expect(new Set(normalized.map((page) => page.title)).size).toBe(7);
  expect(new Set(normalized.map((page) => page.description)).size).toBe(7);
  expect(new Set(normalized.map((page) => page.targetQuery)).size).toBe(7);
});

it("is pure how-to: no 'not investment advice' note, a dated lastmod that is not in the future", () => {
  const today = new Date().toISOString().slice(0, 10);
  for (const page of normalized) {
    expect(page.adviceNote, page.path).toBe(false);
    expect(page.lastmod <= today, page.path).toBe(true);
    expect(page.lastmod >= "2026-11-29", page.path).toBe(true);
  }
});

describe.each(normalized.map((page) => [page.path, page]))("%s", (_path, page) => {
  it("renders one h1, the updated line that matches lastmod, no advice note and a real article", () => {
    const { container } = renderPage(page);
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(page.heading);
    const time = screen.getByText(formatUpdated(page.lastmod, "cs")).closest("time");
    expect(time).toHaveAttribute("datetime", page.lastmod);
    expect(screen.getByText(/Aktualizováno/)).toBeInTheDocument();
    expect(screen.queryByRole("note")).not.toBeInTheDocument();

    const article = container.querySelector(".content-body");
    expect(article.querySelectorAll("h2").length).toBeGreaterThanOrEqual(3);
    expect(article.querySelector("h1")).toBeNull();
    expect(article.textContent.length).toBeGreaterThan(2500);
  });

  it("renders without a browser: static markup, no script, no image, no placeholder text", () => {
    const Body = bodyFor(page);
    const html = renderToStaticMarkup(<Body />);
    expect(html).not.toMatch(/<script|<img|<figure|<iframe/i);
    expect(html).not.toMatch(/TODO|TBD|lorem|placeholder|screenshot|\[obrázek/i);
    expect(html).not.toMatch(/style=|#[0-9a-f]{6}\b/i);
  });

  it("names nothing the cloud edition does not offer and no unverified broker importer", () => {
    const Body = bodyFor(page);
    const html = renderToStaticMarkup(<Body />);
    for (const text of [html, page.title, page.description]) {
      expect(text).not.toMatch(/Tax Report|Screener|Options|Polymarket|daňový report|Degiro|XTB|eToro|Interactive Brokers|IBKR/i);
    }
  });

  it("links only to the other help articles, the S8 guide, the support address and the legal pages", () => {
    const Body = bodyFor(page);
    const hrefs = [...renderToStaticMarkup(<Body />).matchAll(/href="([^"]+)"/g)].map(([, href]) => href);
    for (const href of hrefs) {
      if (href.startsWith("mailto:")) expect(href).toBe("mailto:support@portfyl.com");
      else if (S8_GUIDE_PATH && href === S8_GUIDE_PATH) expect(page.path).toBe("/napoveda/import-csv-nahled-a-vraceni/");
      else expect(normalized.map((other) => other.path), `${page.path} links to ${href}`).toContain(href);
      expect(href, href).not.toBe(page.path);
    }
  });

  it("keeps the source free of hooks, browser globals, raw HTML and script tags", () => {
    const source = sourceFor(page);
    expect(source).not.toMatch(/dangerouslySetInnerHTML|<script|window\.|document\.|localStorage|useEffect|useState/);
    expect(source).toMatch(/export default function Body/);
  });
});

it("article 2 names the S8 guide through one constant, null or the path of a registered page", () => {
  const page = normalized.find((candidate) => candidate.path === "/napoveda/import-csv-nahled-a-vraceni/");
  const source = sourceFor(page);
  expect(source).toMatch(/const T212_EXPORT_GUIDE_PATH = (null|"[^"]+");/);
  expect(source).toMatch(/TODO\(SEO plan S8\)/);
  if (S8_GUIDE_PATH) {
    expect(CONTENT_PAGES.map((other) => other.path), "S8 guide path must be a registered page").toContain(S8_GUIDE_PATH);
  }
  expect(source.indexOf("T212_EXPORT_GUIDE_PATH")).toBeLessThan(source.indexOf("export default function Body"));
  expect(source).not.toMatch(/jak-stahnout-export-trading-212/);
});

it("every article links to at least one sibling, so the set reads as one help centre", () => {
  for (const page of normalized) {
    const Body = bodyFor(page);
    const hrefs = [...renderToStaticMarkup(<Body />).matchAll(/href="(\/napoveda\/[^"]+)"/g)].map(([, href]) => href);
    expect(hrefs.length, page.path).toBeGreaterThanOrEqual(2);
  }
});
