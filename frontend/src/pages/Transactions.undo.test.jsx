import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import Transactions from "./Transactions";

const api = vi.hoisted(() => ({
  fetchTransactionsPage: vi.fn(),
  createTransaction: vi.fn(),
  deleteTransaction: vi.fn(),
  fetchAllTradeNotes: vi.fn(),
  upsertTradeNote: vi.fn(),
}));
const ui = vi.hoisted(() => ({
  confirm: vi.fn(),
  toast: { success: vi.fn(), error: vi.fn() },
}));

vi.mock("../api", () => api);
vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD", rate: 22 }),
  usePortfolio: () => ({ isCombined: false, activePortfolios: [] }),
}));
vi.mock("../components/StockDetail", () => ({
  TickerLink: ({ ticker, children }) => <span>{children || ticker}</span>,
}));
vi.mock("../components/TradeNoteModal", () => ({ default: () => null }));
vi.mock("../components/ui/ConfirmDialog", () => ({ useConfirm: () => ui.confirm }));
vi.mock("../components/ui/Toast", () => ({ useToast: () => ui.toast }));

const ROW = {
  id: "txn-1", date: "2024-01-01", ticker: "AAPL", type: "buy", shares: 10, price: 150, currency: "USD", notes: "manual entry",
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={["/transactions"]}>
        <Transactions />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

async function pressDelete() {
  renderPage();
  const buttons = await screen.findAllByRole("button", { name: /delete buy aapl on 2024-01-01/i });
  fireEvent.click(buttons[0]);
  await waitFor(() => expect(api.deleteTransaction).toHaveBeenCalledTimes(1));
}

async function deleteFirstRow() {
  await pressDelete();
  await waitFor(() => expect(ui.toast.success).toHaveBeenCalled());
  return ui.toast.success.mock.calls.at(-1);
}

beforeEach(() => {
  vi.clearAllMocks();
  ui.confirm.mockResolvedValue(true);
  api.fetchTransactionsPage.mockResolvedValue({ items: [ROW], total: 1, offset: 0, limit: 50 });
  api.fetchAllTradeNotes.mockResolvedValue([]);
  api.deleteTransaction.mockResolvedValue({ ok: true });
  api.createTransaction.mockResolvedValue({ id: "txn-2" });
  api.upsertTradeNote.mockResolvedValue({});
});

describe("undo a deleted transaction (audit 150)", () => {
  it("offers Undo in the toast that confirms the delete", async () => {
    const [message, options] = await deleteFirstRow();

    expect(message).toBe("Transaction deleted");
    expect(options.action.label).toBe("Undo");
    expect(options.duration).toBeGreaterThanOrEqual(8000);
  });

  it("Undo creates the same transaction again", async () => {
    const [, options] = await deleteFirstRow();

    options.action.onClick();

    await waitFor(() => expect(api.createTransaction).toHaveBeenCalledTimes(1));
    expect(api.createTransaction).toHaveBeenCalledWith(
      { ticker: "AAPL", type: "buy", shares: 10, price: 150, currency: "USD", date: "2024-01-01", notes: "manual entry" },
      undefined,
    );
    await waitFor(() => expect(ui.toast.success).toHaveBeenLastCalledWith("Transaction restored"));
    expect(api.upsertTradeNote).not.toHaveBeenCalled();
  });

  it("Undo also brings the trade note back to the new transaction", async () => {
    api.fetchAllTradeNotes.mockResolvedValue([
      { transaction_id: "txn-1", content: "my thesis", tags: "dip-buy", sentiment: "bullish" },
    ]);
    const [, options] = await deleteFirstRow();

    options.action.onClick();

    await waitFor(() => expect(api.upsertTradeNote).toHaveBeenCalledTimes(1));
    expect(api.upsertTradeNote).toHaveBeenCalledWith(
      "txn-2",
      { content: "my thesis", tags: "dip-buy", sentiment: "bullish" },
      undefined,
    );
  });

  it("says so when the transaction cannot be restored", async () => {
    api.createTransaction.mockRejectedValueOnce({ response: { data: { detail: "Plan limit reached" } } });
    const [, options] = await deleteFirstRow();

    options.action.onClick();

    await waitFor(() => expect(ui.toast.error).toHaveBeenCalledWith("Plan limit reached"));
  });

  it("offers nothing when the delete itself failed", async () => {
    api.deleteTransaction.mockRejectedValueOnce({ response: { data: { detail: "Broker-managed" } } });

    await pressDelete();

    await waitFor(() => expect(ui.toast.error).toHaveBeenCalledWith("Broker-managed"));
    expect(ui.toast.success).not.toHaveBeenCalled();
  });
});
