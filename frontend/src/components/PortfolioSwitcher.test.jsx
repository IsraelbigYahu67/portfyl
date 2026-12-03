import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { legacyColorClassesIn } from "../test/legacyClasses";
import PortfolioSwitcher from "./PortfolioSwitcher";

const PORTFOLIOS = [
  { id: "p-1", name: "Main", is_default: true, transaction_count: 3 },
  { id: "p-2", name: "Side", is_default: false, transaction_count: 0 },
];

vi.mock("../App", () => ({
  usePortfolio: () => ({
    activePortfolios: PORTFOLIOS,
    portfolios: PORTFOLIOS,
    current: PORTFOLIOS[0],
    setCurrentId: vi.fn(),
    refetchPortfolios: vi.fn().mockResolvedValue({}),
  }),
}));
vi.mock("../api", () => ({
  createPortfolio: vi.fn(),
  deletePortfolio: vi.fn(),
  updatePortfolio: vi.fn(),
}));
vi.mock("./ui/ConfirmDialog", () => ({ useConfirm: () => vi.fn() }));
vi.mock("./ui/Toast", () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn() }) }));

function renderInSidebar() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <aside data-testid="sidebar">
        <PortfolioSwitcher />
      </aside>
    </QueryClientProvider>,
  );
  fireEvent.click(screen.getByRole("button", { name: /switch portfolio/i }));
}

describe("PortfolioSwitcher dialogs", () => {
  it("renders the New portfolio dialog outside the sidebar so it covers the page", () => {
    renderInSidebar();
    fireEvent.click(screen.getByRole("button", { name: "New portfolio" }));

    const dialog = screen.getByRole("dialog", { name: "New portfolio" });
    expect(screen.getByTestId("sidebar")).not.toContainElement(dialog);
    expect(dialog.parentElement.parentElement).toBe(document.body);
    expect(screen.getByRole("textbox", { name: "Portfolio name" })).toHaveFocus();

    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("renders the Rename dialog outside the sidebar and closes on backdrop click", () => {
    renderInSidebar();
    fireEvent.click(screen.getByRole("button", { name: "Rename Side" }));

    const dialog = screen.getByRole("dialog", { name: "Rename “Side”" });
    expect(screen.getByTestId("sidebar")).not.toContainElement(dialog);
    expect(screen.getByRole("textbox", { name: "Portfolio name" })).toHaveValue("Side");

    fireEvent.mouseDown(dialog.parentElement);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});

describe("PortfolioSwitcher rows", () => {
  it("rows show only the portfolio name, no transaction count", () => {
    renderInSidebar();
    expect(screen.getAllByText("Main").length).toBeGreaterThan(0);
    expect(screen.getByText("Side")).toBeInTheDocument();
    expect(screen.queryByText(/transaction/i)).not.toBeInTheDocument();
  });

  it("compact (phone) variant lists only the portfolio names", () => {
    render(
      <QueryClientProvider client={new QueryClient()}>
        <PortfolioSwitcher compact />
      </QueryClientProvider>,
    );
    fireEvent.click(screen.getByRole("button", { name: /switch portfolio/i }));
    expect(screen.getByText("Side")).toBeInTheDocument();
    expect(screen.queryByText(/transaction/i)).not.toBeInTheDocument();
  });

  it("shows a broker icon on every row and staggers the rows in", () => {
    renderInSidebar();
    const icons = document.querySelectorAll("[data-broker]");
    expect(icons).toHaveLength(PORTFOLIOS.length);
    const rows = document.querySelectorAll(".pf-row");
    expect(rows).toHaveLength(PORTFOLIOS.length);
    expect(rows[1].style.getPropertyValue("--i")).toBe("1");
    expect(document.querySelector(".pf-menu")).not.toBeNull();
  });

  it("uses no legacy color classes", async () => {
    expect(await legacyColorClassesIn(new URL("./PortfolioSwitcher.jsx", import.meta.url))).toEqual([]);
  });
});
