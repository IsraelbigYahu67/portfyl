import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { I18nProvider } from "../i18n/I18nProvider";
import { ROADMAP } from "../lib/roadmap";
import RoadmapSection from "./RoadmapSection";

describe("RoadmapSection", () => {
  it("has a Roadmap heading and says it is not a commitment", () => {
    render(<RoadmapSection />);
    expect(screen.getByRole("heading", { level: 2, name: "Roadmap" })).toBeInTheDocument();
    expect(screen.getByText(/direction, not a promise/i)).toBeVisible();
  });

  it("lists every item in file order with its status", () => {
    render(<RoadmapSection />);
    const items = screen.getAllByRole("listitem");
    expect(items).toHaveLength(ROADMAP.length);
    items.forEach((li, index) => {
      expect(within(li).getByRole("heading", { level: 3 })).toHaveTextContent(ROADMAP[index].title);
      const label = { "in-progress": "In progress", planned: "Planned", done: "Done" }[ROADMAP[index].status];
      expect(within(li).getByText(label)).toBeInTheDocument();
    });
  });

  it("shows the Czech text in Czech", async () => {
    render(<I18nProvider initial="cs"><RoadmapSection /></I18nProvider>);
    const titles = (await screen.findAllByRole("heading", { level: 3 })).map((h) => h.textContent);
    expect(titles).toEqual(ROADMAP.map((item) => item.cs.title));
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Plán vývoje");
  });

  it("renders text as plain text, not markup", () => {
    const { container } = render(<RoadmapSection />);
    expect(container.querySelector("script, img, a")).toBeNull();
  });
});
