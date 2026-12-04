import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import Transactions from "./Transactions";

const api = vi.hoisted(() => ({
  fetchTransactionsPage: vi.fn(),
  createTransaction: vi.fn(),
  deleteTransaction: vi.fn(),
  fetchAllTradeNotes: vi.fn(),
}));

const portfolioState = vi.hoisted(() => ({ value: null }));
const noteModal = vi.hoisted(() => vi.fn(() => null));

vi.mock("../api", () => api);
vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD", rate: 22 }),
  usePortfolio: () => portfolioState.value,
}));
vi.mock("../components/StockDetail", () => ({
  TickerLink: ({ ticker, children }) => <span>{children || ticker}</span>,
}));
vi.mock("../components/TradeNoteModal", () => ({ default: (props) => noteModal(props) }));
vi.mock("../components/ui/ConfirmDialog", () => ({ useConfirm: () => () => Promise.resolve(true) }));
vi.mock("../components/ui/Toast", () => ({
  useToast: () => ({ success: vi.fn(), error: vi.fn() }),
}));

const P1 = { id: "p-1", name: "Trading 212", color: "#112233" };
const P2 = { id: "p-2", name: "IBKR", color: null };

const page = () => ({
  items: [
    { id: "t-1", date: "2024-01-01", ticker: "AAPL", type: "buy", shares: 10, price: 150, currency: "USD", notes: null, portfolio: P1 },
    { id: "t-2", date: "2024-02-01", ticker: "MSFT", type: "buy", shares: 5, price: 300, currency: "USD", notes: null, portfolio: P2 },
  ],
  total: 2,
  offset: 0,
  limit: 50,
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={["/transactions"]}>
        <Transactions />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Transactions in the combined view", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.fetchAllTradeNotes.mockResolvedValue([]);
    api.fetchTransactionsPage.mockResolvedValue(page());
    api.deleteTransaction.mockResolvedValue({});
    api.createTransaction.mockResolvedValue({});
    portfolioState.value = { isCombined: true, activePortfolios: [P1, P2] };
  });

  it("shows portfolio column only when combined", async () => {
    const { unmount } = renderPage();
    await screen.findAllByText("AAPL");
    const table = screen.getByRole("table");
    expect(within(table).getByRole("columnheader", { name: "Portfolio" })).toBeInTheDocument();
    expect(within(table).getByText("Trading 212")).toBeInTheDocument();
    expect(within(table).getByText("IBKR")).toBeInTheDocument();
    unmount();

    portfolioState.value = { isCombined: false, activePortfolios: [P1] };
    renderPage();
    await screen.findAllByText("AAPL");
    expect(within(screen.getByRole("table")).queryByRole("columnheader", { name: "Portfolio" })).not.toBeInTheDocument();
  });

  it("delete from combined view sends the row's portfolio", async () => {
    renderPage();
    await screen.findAllByText("MSFT");
    fireEvent.click(screen.getAllByRole("button", { name: /Delete Buy MSFT on 2024-02-01/ })[0]);
    await waitFor(() => expect(api.deleteTransaction).toHaveBeenCalledWith("t-2", "p-2"));
  });

  it("delete in a single portfolio names no portfolio", async () => {
    portfolioState.value = { isCombined: false, activePortfolios: [P1] };
    renderPage();
    await screen.findAllByText("MSFT");
    fireEvent.click(screen.getAllByRole("button", { name: /Delete Buy MSFT on 2024-02-01/ })[0]);
    await waitFor(() => expect(api.deleteTransaction).toHaveBeenCalledWith("t-2", undefined));
  });

  it("note editing from the combined view targets the row's portfolio", async () => {
    renderPage();
    await screen.findAllByText("AAPL");
    fireEvent.click(screen.getAllByRole("button", { name: /Add note for AAPL/ })[0]);
    await waitFor(() => expect(noteModal).toHaveBeenCalled());
    expect(noteModal.mock.calls.at(-1)[0].portfolioId).toBe("p-1");
  });

  it("add in combined view requires picking a portfolio", async () => {
    renderPage();
    await screen.findAllByText("AAPL");
    fireEvent.click(screen.getByRole("button", { name: /^add$/i }));
    fireEvent.change(screen.getByPlaceholderText("e.g. AAPL"), { target: { value: "KO" } });
    fireEvent.change(screen.getByPlaceholderText("e.g. 10"), { target: { value: "5" } });
    fireEvent.change(screen.getByPlaceholderText("e.g. 185.50"), { target: { value: "60" } });

    const submit = within(screen.getByRole("dialog")).getByRole("button", { name: /^add$/i });
    expect(submit).toBeDisabled();
    fireEvent.submit(screen.getByPlaceholderText("e.g. AAPL").closest("form"));
    expect(api.createTransaction).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("combobox", { name: "Portfolio" }));
    fireEvent.click(document.querySelector('[role="option"][data-value="p-2"]'));
    expect(submit).toBeEnabled();
    fireEvent.submit(screen.getByPlaceholderText("e.g. AAPL").closest("form"));

    await waitFor(() => expect(api.createTransaction).toHaveBeenCalledTimes(1));
    const [payload, portfolioId] = api.createTransaction.mock.calls[0];
    expect(payload).toMatchObject({ ticker: "KO", shares: 5, price: 60 });
    expect(portfolioId).toBe("p-2");
  });

  it("add in combined view focuses the portfolio picker and its placeholder cannot be chosen", async () => {
    renderPage();
    await screen.findAllByText("AAPL");
    fireEvent.click(screen.getByRole("button", { name: /^add$/i }));

    const picker = screen.getByRole("combobox", { name: "Portfolio" });
    await waitFor(() => expect(picker).toHaveFocus());
    expect(picker).toHaveTextContent("Choose a portfolio");

    // The placeholder is not a listed choice, so nothing shows a checkmark.
    fireEvent.click(picker);
    const values = [...document.querySelectorAll('[role="option"]')].map((o) => o.dataset.value);
    expect(values).toEqual(["p-1", "p-2"]);
    expect(document.querySelector('[role="option"][aria-selected="true"]')).toBeNull();

    fireEvent.click(document.querySelector('[role="option"][data-value="p-1"]'));
    expect(picker).toHaveTextContent("Trading 212");
    fireEvent.click(picker);
    expect([...document.querySelectorAll('[role="option"]')].map((o) => o.dataset.value)).toEqual(["p-1", "p-2"]);
  });

  it("add in a single portfolio focuses the ticker, not a picker", async () => {
    portfolioState.value = { isCombined: false, activePortfolios: [P1] };
    renderPage();
    await screen.findAllByText("AAPL");
    fireEvent.click(screen.getByRole("button", { name: /^add$/i }));
    await waitFor(() => expect(screen.getByPlaceholderText("e.g. AAPL")).toHaveFocus());
  });

  it("add in a single portfolio has no portfolio picker", async () => {
    portfolioState.value = { isCombined: false, activePortfolios: [P1] };
    renderPage();
    await screen.findAllByText("AAPL");
    fireEvent.click(screen.getByRole("button", { name: /^add$/i }));
    expect(screen.queryByRole("combobox", { name: "Portfolio" })).not.toBeInTheDocument();
  });
});
