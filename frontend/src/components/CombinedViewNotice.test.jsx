import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { legacyColorClassesIn } from "../test/legacyClasses";
import CombinedViewNotice from "./CombinedViewNotice";

const PORTFOLIOS = [
  { id: "p-1", name: "Main", is_default: true },
  { id: "p-2", name: "Side", is_default: false },
];

const state = vi.hoisted(() => ({ value: null }));
vi.mock("../App", () => ({ usePortfolio: () => state.value }));

describe("CombinedViewNotice", () => {
  const setCurrentId = vi.fn();

  beforeEach(() => {
    setCurrentId.mockReset();
  });

  it("renders nothing for a single portfolio", () => {
    state.value = { isCombined: false, activePortfolios: PORTFOLIOS, setCurrentId };
    const { container } = render(<CombinedViewNotice />);
    expect(container).toBeEmptyDOMElement();
  });

  it("lists portfolios and switches on click", () => {
    state.value = { isCombined: true, activePortfolios: PORTFOLIOS, setCurrentId };
    render(<CombinedViewNotice />);
    expect(screen.getByText("This page works with one portfolio.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Main" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Side" }));
    expect(setCurrentId).toHaveBeenCalledWith("p-2");
  });

  it("renders an optional title as the status label", () => {
    state.value = { isCombined: true, activePortfolios: PORTFOLIOS, setCurrentId };
    render(<CombinedViewNotice title="Your position" />);
    expect(screen.getByRole("heading", { name: "Your position" })).toBeInTheDocument();
    expect(screen.getByRole("status", { name: "Your position" })).toBeInTheDocument();
  });

  it("has no heading without a title", () => {
    state.value = { isCombined: true, activePortfolios: PORTFOLIOS, setCurrentId };
    render(<CombinedViewNotice />);
    expect(screen.queryByRole("heading")).not.toBeInTheDocument();
  });

  it("sizes to its content with one shared max width, raised or flat", () => {
    state.value = { isCombined: true, activePortfolios: PORTFOLIOS, setCurrentId };
    const { rerender } = render(<CombinedViewNotice />);
    let notice = screen.getByRole("status");
    expect(notice).toHaveClass("card", "max-w-3xl", "self-start");
    rerender(<CombinedViewNotice flat />);
    notice = screen.getByRole("status");
    expect(notice).toHaveClass("bg-surface", "rounded-xl", "max-w-3xl", "self-start");
    expect(notice).not.toHaveClass("card");
  });

  it("uses no legacy color classes", async () => {
    expect(await legacyColorClassesIn(new URL("./CombinedViewNotice.jsx", import.meta.url))).toEqual([]);
  });
});
