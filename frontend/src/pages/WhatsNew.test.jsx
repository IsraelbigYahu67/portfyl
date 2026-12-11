import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";

import { CHANGELOG, CHANGELOG_SEEN_KEY, latestChangelogDate } from "../lib/changelog";
import { I18nProvider } from "../i18n/I18nProvider";
import WhatsNew from "./WhatsNew";

describe("What's new page", () => {
  beforeEach(() => localStorage.clear());

  it("lists every entry under a month heading, newest month first", () => {
    render(<MemoryRouter><WhatsNew /></MemoryRouter>);
    expect(screen.getByRole("heading", { level: 1, name: "What's new" })).toBeInTheDocument();
    const months = screen.getAllByRole("heading", { level: 2 });
    expect(months.length).toBeGreaterThanOrEqual(1);
    expect(months[0]).toHaveTextContent("December 2026");
    const titles = screen.getAllByRole("article").map((a) => within(a).getByRole("heading", { level: 3 }).textContent);
    expect(titles).toEqual(CHANGELOG.map((entry) => entry.title));
  });

  it("shows only what has shipped, with no roadmap or plans", () => {
    render(<MemoryRouter><WhatsNew /></MemoryRouter>);
    expect(screen.queryByRole("heading", { name: /roadmap/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/direction, not a promise/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/^(Planned|In progress)$/)).not.toBeInTheDocument();
  });

  it("shows a translated tag on each entry", () => {
    render(<MemoryRouter><WhatsNew /></MemoryRouter>);
    const first = screen.getAllByRole("article")[0];
    expect(within(first).getByText(/^(New|Improved|Security)$/)).toBeInTheDocument();
  });

  it("records the newest entry as seen", () => {
    render(<MemoryRouter><WhatsNew /></MemoryRouter>);
    expect(localStorage.getItem(CHANGELOG_SEEN_KEY)).toBe(latestChangelogDate(CHANGELOG));
  });

  it("shows the Czech text in Czech", async () => {
    render(<I18nProvider initial="cs"><MemoryRouter><WhatsNew /></MemoryRouter></I18nProvider>);
    const articles = await screen.findAllByRole("article");
    const titles = articles.map((a) => within(a).getByRole("heading", { level: 3 }).textContent);
    expect(titles).toEqual(CHANGELOG.map((entry) => entry.cs.title));
  });
});
