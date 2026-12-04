import { render, screen } from "@testing-library/react";
import LandingFooter from "./LandingFooter";
import AnalyticsProvider from "../../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../../analytics/analyticsClient";
import { COPY } from "../../pages/welcomeCopy";
import { HAS_PUBLIC_HOME } from "../../lib/routes";
import { CONTENT_PAGES } from "../../seo/pages";

function renderFooter(language) {
  const adapter = createMemoryAdapter();
  return render(
    <AnalyticsProvider initialConsent="pending" adapterFactory={() => adapter}>
      <LandingFooter copy={COPY[language]} language={language} />
    </AnalyticsProvider>,
  );
}

// The help centre is a public cloud page and exists in Czech only.
it("links the Czech help centre from the Czech footer in the cloud edition only", () => {
  renderFooter("cs");
  const link = screen.queryByRole("link", { name: COPY.cs.footer.help });
  if (HAS_PUBLIC_HOME) expect(link).toHaveAttribute("href", "/napoveda/");
  else expect(link).not.toBeInTheDocument();
});

it("shows no help centre link in the English footer, which has no articles to link", () => {
  renderFooter("en");
  expect(screen.queryByRole("link", { name: /help|nápověda/i })).not.toBeInTheDocument();
});

// The guides column is how crawlers reach the articles from pages already in
// the index, so a stale path here silently orphans a page again.
it.each(["cs", "en", "de"])("lists only registered %s content pages in the guides column", (language) => {
  const links = COPY[language].footer.guideLinks ?? [];
  const pages = new Map(CONTENT_PAGES.map((page) => [page.path, page]));
  for (const [path] of links) {
    expect(pages.get(path), path).toBeDefined();
    expect(pages.get(path).language, path).toBe(language);
    expect(pages.get(path).noindex ?? false, path).toBe(false);
  }
  expect(new Set(links.map(([path]) => path)).size).toBe(links.length);
});

it("shows the guides column in the cloud edition only", () => {
  renderFooter("cs");
  const nav = screen.queryByRole("navigation", { name: COPY.cs.footer.guides });
  if (!HAS_PUBLIC_HOME) {
    expect(nav).not.toBeInTheDocument();
    return;
  }
  for (const [path, label] of COPY.cs.footer.guideLinks) {
    expect(screen.getByRole("link", { name: label })).toHaveAttribute("href", path);
  }
});

it("shows no guides column in the German footer, which has no articles", () => {
  renderFooter("de");
  expect(screen.queryByRole("heading", { name: /ratgeber|guides|průvodci/i })).not.toBeInTheDocument();
});
