import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import AppScope from "./AppScope";
import { NEU_TOKENS } from "../../../lib/themeTokens";

describe("AppScope", () => {
  it("draws its children inside one element carrying the app's default Premium tokens", () => {
    const { container } = render(<AppScope language="en"><p>child</p></AppScope>);
    const frame = container.querySelector(".welcome-minidemo-app");
    expect(frame).not.toBeNull();
    expect(frame).toHaveTextContent("child");
    expect(frame.style.getPropertyValue("--surface-card")).toBe(NEU_TOKENS.surfaceCard);
    expect(frame.style.getPropertyValue("--radius-card")).toBe(NEU_TOKENS.radiusCard);
    expect(frame.style.getPropertyValue("--chart-1")).toBe(NEU_TOKENS.chart[0]);
  });

  it("never sets the theme class on the frame or the document (nothing leaks out)", () => {
    const { container } = render(<AppScope language="en"><p>child</p></AppScope>);
    expect(container.querySelector(".welcome-minidemo-app").className).not.toMatch(/theme-/);
    expect(document.documentElement.classList.contains("theme-premium")).toBe(false);
  });
});
