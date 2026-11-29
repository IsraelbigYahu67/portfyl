import { readFile } from "node:fs/promises";
import { renderToString } from "react-dom/server";
import { render, screen } from "@testing-library/react";
import VideoLink, { videoDescriptionLink, youtubeWatchUrl } from "./VideoLink";
import { sourcePath } from "../../test/sourcePath";

const props = { videoId: "dQw4w9WgXcQ", title: "Trading 212: first look", durationLabel: "3 min", utmCampaign: "t212-first-look" };

it("renders one plain link to the YouTube watch URL that opens in a new tab", () => {
  render(<VideoLink {...props} />);
  const link = screen.getByRole("link", { name: /Trading 212: first look/ });
  expect(link).toHaveAttribute("href", "https://www.youtube.com/watch?v=dQw4w9WgXcQ");
  expect(link).toHaveAttribute("target", "_blank");
  expect(link).toHaveAttribute("rel", "noopener noreferrer");
  expect(link.getAttribute("href")).not.toMatch(/utm_/);
  expect(screen.getAllByRole("link")).toHaveLength(1);
});

it("names the link with the YouTube destination, the new tab and the duration", () => {
  render(<VideoLink {...props} />);
  const link = screen.getByRole("link");
  expect(link).toHaveAccessibleName(/Watch on YouTube · 3 min \(opens in a new tab\)/);
  expect(link).not.toHaveAttribute("tabindex");
});

it("takes its strings from the labels prop", () => {
  render(<VideoLink {...props} labels={{ watch: "Přehrát na YouTube", newTab: "otevře se na nové kartě" }} />);
  expect(screen.getByRole("link")).toHaveAccessibleName(/Přehrát na YouTube · 3 min \(otevře se na nové kartě\)/);
});

it("draws a placeholder with a play icon when there is no thumbnail, and a local image when there is", () => {
  const { container, rerender } = render(<VideoLink {...props} />);
  expect(container.querySelector("img")).toBeNull();
  expect(container.querySelector("svg.video-link-play")).toHaveAttribute("aria-hidden", "true");
  rerender(<VideoLink {...props} thumbnail="/content/videos/t212-first-look.jpg" />);
  const img = container.querySelector("img");
  expect(img).toHaveAttribute("src", "/content/videos/t212-first-look.jpg");
  expect(img).toHaveAttribute("alt", "");
});

it("loads nothing from YouTube or ytimg when it renders: no iframe, script, or third-party image", () => {
  const html = renderToString(<VideoLink {...props} />);
  expect(html).not.toMatch(/<iframe|<script|ytimg|<img/i);
  expect(html.match(/https?:\/\/[^"\s]+/g)).toEqual(["https://www.youtube.com/watch?v=dQw4w9WgXcQ"]);
});

it("renders to a string on the server without window or localStorage", () => {
  const html = renderToString(<VideoLink {...props} />);
  expect(html).toContain("Trading 212: first look");
  expect(html).toContain("data-video-slug=\"t212-first-look\"");
});

it("renders nothing for an invalid video id or a missing title", () => {
  const { container, rerender } = render(<VideoLink {...props} videoId="short" />);
  expect(container).toBeEmptyDOMElement();
  rerender(<VideoLink {...props} videoId='a"onmouseover=x' />);
  expect(container).toBeEmptyDOMElement();
  rerender(<VideoLink {...props} title="" />);
  expect(container).toBeEmptyDOMElement();
});

describe("videoDescriptionLink", () => {
  it("adds the YouTube UTM to our own pages only", () => {
    expect(videoDescriptionLink("/guides/trading-212", "t212-first-look"))
      .toBe("https://portfyl.com/guides/trading-212?utm_source=youtube&utm_medium=video&utm_campaign=t212-first-look");
    expect(videoDescriptionLink("https://portfyl.com/", "t212-first-look"))
      .toBe("https://portfyl.com/?utm_source=youtube&utm_medium=video&utm_campaign=t212-first-look");
  });

  it("leaves other destinations, and a bad slug, unchanged", () => {
    expect(videoDescriptionLink("https://example.com/page", "t212-first-look")).toBe("https://example.com/page");
    expect(videoDescriptionLink("https://portfyl.com.evil.test/", "t212-first-look")).toBe("https://portfyl.com.evil.test/");
    expect(videoDescriptionLink("/guides/x", "Has Spaces")).toBe("/guides/x");
    expect(youtubeWatchUrl("dQw4w9WgXcQ")).toBe("https://www.youtube.com/watch?v=dQw4w9WgXcQ");
  });
});

describe("VideoLink.css", () => {
  const css = () => readFile(sourcePath(new URL("./VideoLink.css", import.meta.url)), "utf-8");

  it("holds no hex color: colors come from the Clay tokens", async () => {
    expect((await css()).match(/#[0-9a-fA-F]{3,8}\b/g)).toBeNull();
  });

  it("keeps every declared font-size at or above the 12px readability floor", async () => {
    const sizes = [...(await css()).matchAll(/font-size:\s*(\d+(?:\.\d+)?)(px|rem)/g)].map(([, n, unit]) => (unit === "rem" ? Number(n) * 16 : Number(n)));
    expect(sizes.length).toBeGreaterThan(0);
    expect(sizes.filter((size) => size < 12)).toEqual([]);
  });
});
