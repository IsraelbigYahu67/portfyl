import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";

import Import from "./Import";

// The cloud edition links to the public help centre; the local one does not.
const edition = vi.hoisted(() => ({ helpLinks: true }));
vi.mock("@edition-manifest", () => ({
  get EDITION_HELP_LINKS() {
    return edition.helpLinks;
  },
}));

const mocks = vi.hoisted(() => ({
  previewImportCSV: vi.fn(),
  fetchImportUndo: vi.fn(),
}));

vi.mock("../analytics/useRegisteredActivation", () => ({
  useRegisteredActivation: () => ({ recordPortfolioDataImported: vi.fn() }),
}));
vi.mock("../api", () => ({
  previewImportCSV: mocks.previewImportCSV,
  commitImportCSV: vi.fn(),
  fetchImportUndo: mocks.fetchImportUndo,
  undoLastImport: vi.fn(),
  clearAllTransactions: vi.fn(),
  createPortfolio: vi.fn(),
  deletePortfolio: vi.fn(),
}));
vi.mock("../components/ui/ConfirmDialog", () => ({ useConfirm: () => vi.fn() }));
vi.mock("../components/ui/Toast", () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn() }) }));
vi.mock("../App", () => ({
  usePortfolio: () => ({
    current: { id: "portfolio-id", activation_state: "active" },
    pendingImportPortfolio: null,
    refetchPortfolios: vi.fn(),
    setCurrentId: vi.fn(),
  }),
  useCurrency: () => ({ currency: "CZK", setCurrency: vi.fn() }),
}));

function mount() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={["/import"]}><Import /></MemoryRouter>
    </QueryClientProvider>,
  );
}

async function failPreview(container) {
  const file = new File(["not,a,known,format\n"], "export.csv", { type: "text/csv" });
  fireEvent.change(container.querySelector('input[type="file"]'), { target: { files: [file] } });
  fireEvent.click(await screen.findByRole("button", { name: /preview import/i }));
  return screen.findByRole("alert");
}

describe("Import help links", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    mocks.fetchImportUndo.mockResolvedValue({ available: false, reason: null });
    mocks.previewImportCSV.mockRejectedValue({ response: { data: { detail: "Could not parse CSV: unknown columns" } } });
  });

  it("offers the help articles next to a failed preview in the cloud edition", async () => {
    edition.helpLinks = true;
    const { container } = mount();
    const alert = await failPreview(container);

    const preview = Array.from(alert.querySelectorAll("a")).find((link) => /import preview and undo/.test(link.textContent));
    const broker = Array.from(alert.querySelectorAll("a")).find((link) => /Broker not supported/.test(link.textContent));
    expect(preview).toHaveAttribute("href", "https://portfyl.com/napoveda/import-csv-nahled-a-vraceni/");
    expect(broker).toHaveAttribute("href", "https://portfyl.com/napoveda/nepodporovany-broker/");
    for (const link of [preview, broker]) {
      expect(link).toHaveAttribute("target", "_blank");
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
    }
  });

  it("also links the unsupported-broker article before any file is chosen", () => {
    edition.helpLinks = true;
    mount();
    expect(screen.getByRole("link", { name: /Broker not supported/ })).toHaveAttribute(
      "href",
      "https://portfyl.com/napoveda/nepodporovany-broker/",
    );
  });

  it("shows no help link at all in the local edition", async () => {
    edition.helpLinks = false;
    const { container } = mount();
    const alert = await failPreview(container);
    expect(alert.querySelectorAll("a")).toHaveLength(0);
    expect(document.querySelector('a[href^="https://portfyl.com"]')).toBeNull();
  });
});
