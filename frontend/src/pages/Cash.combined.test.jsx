import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import Cash from "./Cash";
import * as api from "../api";

const P_T212 = { id: "p-t212", name: "Trading 212", color: "#112233" };
const P_IBKR = { id: "p-ibkr", name: "IBKR", color: null };

vi.mock("../api", () => ({
  fetchCash: vi.fn(),
  fetchCashBalance: vi.fn(),
  fetchCashHistory: vi.fn(),
  fetchCashReconciliation: vi.fn(),
  fetchT212Status: vi.fn(),
  fetchT212HistoryStatus: vi.fn(),
  fetchT212Positions: vi.fn(),
  syncT212: vi.fn(),
  retryT212History: vi.fn(),
  createCash: vi.fn(),
  deleteCash: vi.fn(),
}));

vi.mock("../App", () => ({
  useCurrency: () => ({ currency: "USD" }),
  usePortfolio: () => ({ current: null, isCombined: true, activePortfolios: [P_T212, P_IBKR] }),
}));
vi.mock("../components/ui/ConfirmDialog", () => ({ useConfirm: () => () => Promise.resolve(true) }));
vi.mock("../components/ui/Toast", () => ({
  useToast: () => ({ success: vi.fn(), error: vi.fn(), info: vi.fn(), dismiss: vi.fn() }),
}));

const BALANCE = {
  currency: "USD",
  total: 1400,
  total_accrued: 0,
  by_currency: {},
  main_total: 1500,
  portfolios: [
    { portfolio: P_T212, source: "broker", main_amount: 1000, total: 900, total_accrued: 0, by_currency: {} },
    { portfolio: P_IBKR, source: "ledger", main_amount: 500, total: 500, total_accrued: 0, by_currency: {} },
  ],
};

const RECONCILIATION = {
  currency: "USD",
  broker_amount: 1000,
  ledger_amount: 900,
  difference: 100,
  tolerance: 1,
  status: "different",
  portfolios: [
    { portfolio: P_T212, broker_amount: 1000, ledger_amount: 900, difference: 100, status: "different" },
  ],
};

const ROWS = [
  { id: "c-1", type: "deposit", amount: 100, currency: "USD", date: "2024-03-01", note: "A", portfolio: P_T212 },
  { id: "c-2", type: "deposit", amount: 50, currency: "USD", date: "2024-03-02", note: "B", portfolio: P_IBKR },
];

function renderCash() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <Cash />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Cash in the combined view", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.fetchCash.mockResolvedValue(ROWS);
    api.fetchCashBalance.mockResolvedValue(BALANCE);
    api.fetchCashHistory.mockResolvedValue({ currency: "USD", series: [] });
    api.fetchCashReconciliation.mockResolvedValue(RECONCILIATION);
    api.fetchT212Status.mockImplementation((id) => Promise.resolve({ connected: id === "p-t212" }));
    api.fetchT212HistoryStatus.mockResolvedValue({ connected: true, run: null });
    api.fetchT212Positions.mockResolvedValue({ status: "ok" });
    api.syncT212.mockResolvedValue({});
    api.createCash.mockResolvedValue({});
    api.deleteCash.mockResolvedValue({});
  });

  it("cash combined shows a card per portfolio with source labels and total", async () => {
    renderCash();
    expect(await screen.findByText("From broker")).toBeInTheDocument();
    expect(screen.getByText("Calculated from movements")).toBeInTheDocument();
    expect(screen.getByText(/1,000/)).toBeInTheDocument();
    expect(screen.getByText(/\$500/)).toBeInTheDocument();
    // The total of the main figures (1000 broker + 500 ledger).
    expect(screen.getByText("Total").closest("div")).toHaveTextContent(/1,500/);
    // The broker card keeps its own reconciliation.
    expect(screen.getByText(/Differs from your recorded history/i)).toBeInTheDocument();
  });

  it("keeps at least 24px between the per-portfolio raised cards", async () => {
    renderCash();
    const label = await screen.findByText("From broker");
    const grid = label.closest(".grid");
    expect(grid).toHaveClass("gap-6");
    expect(grid).not.toHaveClass("gap-4");
  });

  it("gives the note field a full row on phones", async () => {
    renderCash();
    await screen.findByText("From broker");
    expect(screen.getByLabelText("Note")).toHaveClass("min-w-[10rem]", "flex-1", "max-sm:basis-full");
    expect(screen.getByRole("button", { name: /^add$/i })).toHaveClass("max-sm:w-full");
  });

  it("syncs the Trading 212 portfolio explicitly from its card", async () => {
    renderCash();
    const sync = await screen.findByRole("button", { name: /sync now/i });
    // Only the connected Trading 212 portfolio offers a sync button.
    expect(screen.getAllByRole("button", { name: /sync now/i })).toHaveLength(1);
    expect(api.fetchT212Status).toHaveBeenCalledWith("p-t212");
    fireEvent.click(sync);
    await waitFor(() => expect(api.syncT212).toHaveBeenCalledWith({ portfolioId: "p-t212" }));
  });

  it("interest rate settings hidden when combined", async () => {
    renderCash();
    await screen.findByText("From broker");
    expect(screen.queryByText(/interest rate/i)).not.toBeInTheDocument();
  });

  it("ledger shows a portfolio column and delete targets the row's portfolio", async () => {
    renderCash();
    const table = await screen.findByRole("table");
    const headers = within(table).getAllByRole("columnheader").map((h) => h.textContent.trim());
    expect(headers.slice(0, 3)).toEqual(["Date", "Portfolio", "Type"]);
    fireEvent.click(within(table).getAllByRole("button", { name: /Delete Deposit on 2024-03-02/ })[0]);
    await waitFor(() => expect(api.deleteCash).toHaveBeenCalledWith("c-2", "p-ibkr"));
  });

  it("add cash flow asks for a portfolio", async () => {
    renderCash();
    await screen.findByText("From broker");
    fireEvent.change(screen.getByLabelText("Amount"), { target: { value: "25" } });
    fireEvent.change(document.querySelector('input[type="date"]'), { target: { value: "2024-04-01" } });
    const add = screen.getByRole("button", { name: /^add$/i });
    expect(add).toBeDisabled();

    fireEvent.click(screen.getByRole("combobox", { name: "Portfolio" }));
    fireEvent.click(document.querySelector('[role="option"][data-value="p-ibkr"]'));
    expect(add).toBeEnabled();
    fireEvent.click(add);
    await waitFor(() => expect(api.createCash).toHaveBeenCalledTimes(1));
    const [payload, portfolioId] = api.createCash.mock.calls[0];
    expect(payload).toMatchObject({ type: "deposit", amount: 25, date: "2024-04-01" });
    expect(portfolioId).toBe("p-ibkr");
  });
});
