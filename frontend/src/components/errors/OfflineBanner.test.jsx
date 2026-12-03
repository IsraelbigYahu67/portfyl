import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import OfflineBanner from "./OfflineBanner";

const OFFLINE_TEXT = /you're offline\. portfyl will refresh your data when the connection is back\./i;

function setOnLine(value) {
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value });
  act(() => {
    window.dispatchEvent(new Event(value ? "online" : "offline"));
  });
}

beforeEach(() => {
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value: true });
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("OfflineBanner", () => {
  it("shows nothing while online", () => {
    render(<OfflineBanner />);
    expect(screen.queryByText(OFFLINE_TEXT)).not.toBeInTheDocument();
    expect(screen.queryByText(/back online/i)).not.toBeInTheDocument();
  });

  it("is a polite live region that is already mounted before it has text", () => {
    render(<OfflineBanner />);
    const region = screen.getByRole("status");
    expect(region).toHaveAttribute("aria-live", "polite");
    expect(region).toBeEmptyDOMElement();
  });

  it("shows the offline message when the browser goes offline", () => {
    render(<OfflineBanner />);
    setOnLine(false);
    expect(screen.getByRole("status")).toHaveTextContent(OFFLINE_TEXT);
  });

  it("shows the offline message when it starts offline", () => {
    Object.defineProperty(window.navigator, "onLine", { configurable: true, value: false });
    render(<OfflineBanner />);
    expect(screen.getByText(OFFLINE_TEXT)).toBeInTheDocument();
  });

  it("says Back online for 3 seconds after reconnecting, then disappears", () => {
    render(<OfflineBanner />);
    setOnLine(false);
    setOnLine(true);
    expect(screen.getByText("Back online")).toBeInTheDocument();
    expect(screen.queryByText(OFFLINE_TEXT)).not.toBeInTheDocument();
    act(() => vi.advanceTimersByTime(2900));
    expect(screen.getByText("Back online")).toBeInTheDocument();
    act(() => vi.advanceTimersByTime(200));
    expect(screen.queryByText("Back online")).not.toBeInTheDocument();
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
  });

  it("goes back to the offline message if the connection drops again", () => {
    render(<OfflineBanner />);
    setOnLine(false);
    setOnLine(true);
    setOnLine(false);
    expect(screen.getByText(OFFLINE_TEXT)).toBeInTheDocument();
    act(() => vi.advanceTimersByTime(5000));
    expect(screen.getByText(OFFLINE_TEXT)).toBeInTheDocument();
  });
});
