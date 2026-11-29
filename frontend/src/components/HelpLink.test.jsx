import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import HelpLink from "./HelpLink";
import { HELP_ARTICLES, helpArticleUrl } from "../lib/helpArticles";

const edition = vi.hoisted(() => ({ helpLinks: true }));
vi.mock("@edition-manifest", () => ({
  get EDITION_HELP_LINKS() {
    return edition.helpLinks;
  },
}));

// The help articles the registry (src/seo/pages/napoveda-<slug>.js) ships.
const ARTICLE_FILES = Object.keys(import.meta.glob("../seo/pages/napoveda-*.js"));

describe("HelpLink", () => {
  it("renders an absolute, new-tab link in the cloud edition", () => {
    edition.helpLinks = true;
    render(<HelpLink article="importPreview" />);
    const link = screen.getByRole("link", { name: /How the import preview and undo work/ });
    expect(link).toHaveAttribute("href", "https://portfyl.com/napoveda/import-csv-nahled-a-vraceni/");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    expect(link).toHaveTextContent("(opens in a new tab)");
  });

  it("renders nothing in the local edition", () => {
    edition.helpLinks = false;
    const { container } = render(<HelpLink article="importPreview" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("renders nothing for an unknown article", () => {
    edition.helpLinks = true;
    const { container } = render(<HelpLink article="nope" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("links only to articles that exist in the help centre", () => {
    for (const article of Object.keys(HELP_ARTICLES)) {
      expect(ARTICLE_FILES.some((file) => file.endsWith(`/napoveda-${HELP_ARTICLES[article].slug}.js`)), article).toBe(true);
      expect(helpArticleUrl(article)).toBe(`https://portfyl.com/napoveda/${HELP_ARTICLES[article].slug}/`);
    }
  });
});
