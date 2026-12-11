import { describe, expect, it } from "vitest";

import { APP_LANGUAGES } from "../i18n/languages";
import { ROADMAP, ROADMAP_STATUSES, localizedRoadmapItem } from "./roadmap";

const OTHER_LANGUAGES = APP_LANGUAGES.map(({ code }) => code).filter((code) => code !== "en");

describe("roadmap data file", () => {
  it("has 5 to 7 items with a valid status, a title, a body and a block in every other app language", () => {
    expect(ROADMAP.length).toBeGreaterThanOrEqual(5);
    expect(ROADMAP.length).toBeLessThanOrEqual(7);
    for (const item of ROADMAP) {
      expect(ROADMAP_STATUSES).toContain(item.status);
      expect(item.title.trim()).not.toBe("");
      expect(item.body.trim()).not.toBe("");
      for (const code of OTHER_LANGUAGES) {
        expect(item[code]?.title?.trim(), `${item.title} / ${code} title`).toBeTruthy();
        expect(item[code]?.body?.trim(), `${item.title} / ${code} body`).toBeTruthy();
      }
    }
  });

  it("lists in-progress items first and done items last", () => {
    const order = ROADMAP.map((item) => ROADMAP_STATUSES.indexOf(item.status));
    expect(order).toEqual([...order].sort((a, b) => a - b));
  });

  it("has no duplicate titles", () => {
    const titles = ROADMAP.map((item) => item.title);
    expect(new Set(titles).size).toBe(titles.length);
  });

  it("promises no dates and leaks no infrastructure, legal internals or prices", () => {
    const text = JSON.stringify(ROADMAP);
    expect(text).not.toMatch(/https?:\/\//i);
    expect(text).not.toMatch(/\b(20\d\d|Q[1-4]|January|February|March|April|June|July|August|September|October|November|December|next (week|month|year)|soon)\b/i);
    expect(text).not.toMatch(/\b(neon|cloud run|firebase|stripe|alembic|migration|postgres|token|secret|gdpr|dpa)\b|€/i);
    expect(text).not.toMatch(/\b(VAT|EUR)\b/);
  });
});

describe("localizedRoadmapItem", () => {
  const item = { status: "planned", title: "T", body: "B", cs: { title: "Č", body: "Ž" }, de: { title: "D", body: "E" } };

  it("returns the block of the language when the item has one, and English otherwise", () => {
    expect(localizedRoadmapItem(item, "cs")).toEqual({ title: "Č", body: "Ž" });
    expect(localizedRoadmapItem(item, "de")).toEqual({ title: "D", body: "E" });
    expect(localizedRoadmapItem(item, "en")).toEqual({ title: "T", body: "B" });
    expect(localizedRoadmapItem(item, "fr")).toEqual({ title: "T", body: "B" });
  });

  it("falls back to English when a block is missing", () => {
    expect(localizedRoadmapItem({ status: "done", title: "T", body: "B" }, "cs")).toEqual({ title: "T", body: "B" });
  });

  it("makes every roadmap item readable in every app language", () => {
    for (const { code } of APP_LANGUAGES) {
      for (const entry of ROADMAP) {
        const { title, body } = localizedRoadmapItem(entry, code);
        expect(title.trim()).not.toBe("");
        expect(body.trim()).not.toBe("");
      }
    }
  });

  it("never claims that wording was checked by native speakers, in any language", () => {
    expect(JSON.stringify(ROADMAP)).not.toMatch(/native|rodil|Muttersprach|nativ|nativo|natif|moedertaal|ojczyst|nativa/i);
  });
});
