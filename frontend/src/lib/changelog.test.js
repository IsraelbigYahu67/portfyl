import { describe, expect, it } from "vitest";

import * as changelog from "./changelog";

const { CHANGELOG, groupByMonth, localizedEntry } = changelog;

const ENTRIES = [
  { date: "2026-12-06", tag: "new", title: "B", body: "b", cs: { title: "Bé", body: "bé" } },
  { date: "2026-12-01", tag: "improved", title: "A", body: "a" },
  { date: "2026-11-29", tag: "new", title: "Z", body: "z" },
];

describe("changelog data file", () => {
  it("has 5 to 20 entries, newest first, with valid dates and tags", () => {
    expect(CHANGELOG.length).toBeGreaterThanOrEqual(5);
    expect(CHANGELOG.length).toBeLessThanOrEqual(20);
    const dates = CHANGELOG.map((entry) => entry.date);
    expect(dates).toEqual([...dates].sort().reverse());
    for (const entry of CHANGELOG) {
      expect(entry.date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
      expect(["new", "improved", "security"]).toContain(entry.tag);
      expect(entry.title.trim()).not.toBe("");
      expect(entry.body.trim()).not.toBe("");
      expect(entry.cs?.title?.trim()).toBeTruthy();
      expect(entry.cs?.body?.trim()).toBeTruthy();
    }
  });

  it("leaks no infrastructure names, URLs or secrets", () => {
    const text = JSON.stringify(CHANGELOG);
    expect(text).not.toMatch(/https?:\/\//i);
    expect(text).not.toMatch(/neon|cloud run|firebase|stripe|alembic|migration|postgres|token|secret/i);
  });
});

describe("groupByMonth", () => {
  it("groups entries by calendar month and keeps the order", () => {
    const groups = groupByMonth(ENTRIES);
    expect(groups.map((group) => group.month)).toEqual(["2026-12", "2026-11"]);
    expect(groups[0].entries.map((entry) => entry.title)).toEqual(["B", "A"]);
  });
});

describe("localizedEntry", () => {
  it("uses the Czech block for cs and English for every other language", () => {
    expect(localizedEntry(ENTRIES[0], "cs")).toEqual({ title: "Bé", body: "bé" });
    expect(localizedEntry(ENTRIES[0], "de")).toEqual({ title: "B", body: "b" });
    expect(localizedEntry(ENTRIES[1], "cs")).toEqual({ title: "A", body: "a" });
  });
});

describe("no seen-tracking", () => {
  it("does not export the sidebar-dot helpers the owner dropped", () => {
    expect(Object.keys(changelog).sort()).toEqual(["CHANGELOG", "groupByMonth", "localizedEntry"]);
  });
});
