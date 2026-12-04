import { render } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import PortfolioTag from "./PortfolioTag";
import { CATEGORICAL } from "../lib/chartTheme";

const dotColor = (portfolio) => {
  const { container, unmount } = render(<PortfolioTag portfolio={portfolio} />);
  const color = container.querySelector('[aria-hidden="true"]').style.backgroundColor;
  unmount();
  return color;
};

describe("PortfolioTag", () => {
  it("shows the colour the user picked", () => {
    expect(dotColor({ id: "p-1", name: "Trading 212", color: "#112233" })).toBe("rgb(17, 34, 51)");
  });

  it("gives portfolios without a colour different chart-series colours", () => {
    const a = dotColor({ id: "11111111-aaaa", name: "Trading 212", color: null });
    const b = dotColor({ id: "22222222-bbbb", name: "IBKR", color: null });
    expect(a).not.toBe("");
    expect(b).not.toBe("");
    expect(a).not.toBe(b);
    expect(CATEGORICAL).toContain(a);
    expect(CATEGORICAL).toContain(b);
  });

  it("keeps the same colour for the same portfolio", () => {
    const p = { id: "33333333-cccc", name: "Degiro", color: null };
    expect(dotColor(p)).toBe(dotColor({ ...p }));
    expect(dotColor(p)).toBe(dotColor({ ...p, name: "Renamed" }));
  });

  it("renders nothing without a portfolio", () => {
    const { container } = render(<PortfolioTag portfolio={null} />);
    expect(container).toBeEmptyDOMElement();
  });
});
