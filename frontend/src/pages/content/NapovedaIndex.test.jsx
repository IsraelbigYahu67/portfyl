// The help centre index (/napoveda/) lists the articles from the registry by
// path prefix; nothing in its body may name an article by hand.
import { readFile } from "node:fs/promises";
import { render, screen, within } from "@testing-library/react";
import Napoveda from "./bodies/napoveda";
import { CONTENT_PAGES } from "../../seo/pages";
import { sourcePath } from "../../test/sourcePath";

const articles = CONTENT_PAGES.filter((page) => page.path.startsWith("/napoveda/") && page.path !== "/napoveda/");

it("registers the seven articles and the index itself", () => {
  expect(articles).toHaveLength(7);
  expect(CONTENT_PAGES.find((page) => page.path === "/napoveda/")).toMatchObject({ language: "cs", body: "napoveda", adviceNote: false });
});

it("lists every registered article as a link with its description, and nothing else", () => {
  render(<Napoveda />);
  const list = screen.getByRole("list");
  const links = within(list).getAllByRole("link");
  expect(links.map((link) => link.getAttribute("href"))).toEqual(articles.map((page) => page.path));
  articles.forEach((page, index) => {
    expect(links[index]).toHaveTextContent(page.heading ?? page.title);
    expect(within(list).getByText(page.description)).toBeInTheDocument();
  });
});

it("has no hand-written article paths in its source", async () => {
  const source = await readFile(sourcePath(new URL("./bodies/napoveda.jsx", import.meta.url)), "utf8");
  expect(source).not.toMatch(/\/napoveda\/[a-z0-9-]+\//);
});
