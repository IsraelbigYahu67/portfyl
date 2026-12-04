import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import Import from "./Import";

const mocks = vi.hoisted(() => ({
  fetchImportUndo: vi.fn(),
  setCurrentId: vi.fn(),
  portfolio: { isCombined: true },
}));

vi.mock("../api", () => ({
  commitImportCSV: vi.fn(),
  fetchImportUndo: mocks.fetchImportUndo,
  previewImportCSV: vi.fn(),
  undoLastImport: vi.fn(),
  createPortfolio: vi.fn(),
  deletePortfolio: vi.fn(),
}));
vi.mock("../components/ui/ConfirmDialog", () => ({ useConfirm: () => vi.fn() }));
vi.mock("../components/ui/Toast", () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn() }) }));
vi.mock("../App", () => ({
  usePortfolio: () => ({
    current: mocks.portfolio.isCombined ? null : { id: "p-1", activation_state: "active" },
    isCombined: mocks.portfolio.isCombined,
    activePortfolios: [{ id: "p-1", name: "Main" }, { id: "p-2", name: "Side" }],
    pendingImportPortfolio: null,
    refetchPortfolios: vi.fn(),
    setCurrentId: mocks.setCurrentId,
  }),
  useCurrency: () => ({ currency: "CZK", setCurrency: vi.fn() }),
}));

function mount() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={["/import"]}><Import /></MemoryRouter>
    </QueryClientProvider>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  mocks.portfolio.isCombined = true;
  mocks.fetchImportUndo.mockResolvedValue(null);
});

it("import shows notice when combined", async () => {
  mount();
  expect(screen.getByText("This page works with one portfolio.")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /download sample/i })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Side" }));
  expect(mocks.setCurrentId).toHaveBeenCalledWith("p-2");
  // Nothing is fetched until a single portfolio is chosen.
  expect(mocks.fetchImportUndo).not.toHaveBeenCalled();
});
