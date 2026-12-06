import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import TradeNoteModal from "./TradeNoteModal";
import { I18nProvider } from "../i18n/I18nProvider";

const mocks = vi.hoisted(() => ({
  fetchTradeNote: vi.fn(),
  upsertTradeNote: vi.fn(),
  deleteTradeNote: vi.fn(),
}));

vi.mock("../api", () => ({
  fetchTradeNote: mocks.fetchTradeNote,
  upsertTradeNote: mocks.upsertTradeNote,
  deleteTradeNote: mocks.deleteTradeNote,
}));

const TXN = { id: "txn-1", type: "buy", shares: 2, ticker: "AAPL", price: 10, date: "2026-01-02" };
const LOADED = { transaction_id: "txn-1", content: "first", tags: null, sentiment: null, updated_at: "2026-12-06T10:00:00+00:00" };

function mount(onClose = vi.fn()) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <I18nProvider initial="en">
        <TradeNoteModal transaction={TXN} onClose={onClose} />
      </I18nProvider>
    </QueryClientProvider>,
  );
  return onClose;
}

const conflictError = (current) => ({ response: { status: 409, data: { detail: { code: "edit_conflict", current } } } });

beforeEach(() => {
  vi.clearAllMocks();
  mocks.fetchTradeNote.mockResolvedValue(LOADED);
  mocks.upsertTradeNote.mockResolvedValue({ ...LOADED, content: "saved" });
});

async function editAndSave(text) {
  const box = await screen.findByLabelText("Your notes");
  await waitFor(() => expect(box).toHaveValue("first"));
  fireEvent.change(box, { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: "Save Note" }));
}

it("saves with the version it loaded", async () => {
  const onClose = mount();
  await editAndSave("second");

  await waitFor(() => expect(mocks.upsertTradeNote).toHaveBeenCalledTimes(1));
  expect(mocks.upsertTradeNote.mock.calls[0][1]).toEqual({
    content: "second",
    tags: null,
    sentiment: null,
    expected_updated_at: "2026-12-06T10:00:00+00:00",
  });
  await waitFor(() => expect(onClose).toHaveBeenCalled());
});

it("sends no version for a note that does not exist yet", async () => {
  mocks.fetchTradeNote.mockResolvedValue({ transaction_id: "txn-1", content: "", tags: null, sentiment: null });
  mount();
  const box = await screen.findByLabelText("Your notes");
  fireEvent.change(box, { target: { value: "new note" } });
  fireEvent.click(screen.getByRole("button", { name: "Save Note" }));

  await waitFor(() => expect(mocks.upsertTradeNote).toHaveBeenCalledTimes(1));
  expect(mocks.upsertTradeNote.mock.calls[0][1]).not.toHaveProperty("expected_updated_at");
});

describe("when the note was changed elsewhere", () => {
  const CURRENT = { ...LOADED, content: "from the other tab", updated_at: "2026-12-06T10:05:00+00:00" };

  it("keeps the modal open and offers to load the latest version or overwrite", async () => {
    mocks.upsertTradeNote.mockRejectedValueOnce(conflictError(CURRENT));
    const onClose = mount();
    await editAndSave("mine");

    expect(await screen.findByRole("alert")).toHaveTextContent(/changed on another device or tab/i);
    expect(onClose).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Load latest version" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Overwrite with mine" })).toBeInTheDocument();
  });

  it("loads the latest version into the form", async () => {
    mocks.upsertTradeNote.mockRejectedValueOnce(conflictError(CURRENT));
    mount();
    await editAndSave("mine");

    fireEvent.click(await screen.findByRole("button", { name: "Load latest version" }));

    expect(screen.getByLabelText("Your notes")).toHaveValue("from the other tab");
    expect(screen.queryByRole("alert")).toBeNull();
    // The next save is checked against the version just loaded.
    fireEvent.click(screen.getByRole("button", { name: "Save Note" }));
    await waitFor(() => expect(mocks.upsertTradeNote).toHaveBeenCalledTimes(2));
    expect(mocks.upsertTradeNote.mock.calls[1][1].expected_updated_at).toBe("2026-12-06T10:05:00+00:00");
  });

  it("overwrites on request, against the newest version", async () => {
    mocks.upsertTradeNote.mockRejectedValueOnce(conflictError(CURRENT));
    const onClose = mount();
    await editAndSave("mine");

    fireEvent.click(await screen.findByRole("button", { name: "Overwrite with mine" }));

    await waitFor(() => expect(mocks.upsertTradeNote).toHaveBeenCalledTimes(2));
    expect(mocks.upsertTradeNote.mock.calls[1][1]).toMatchObject({ content: "mine", expected_updated_at: "2026-12-06T10:05:00+00:00" });
    await waitFor(() => expect(onClose).toHaveBeenCalled());
  });

  it("handles a note that was deleted elsewhere", async () => {
    mocks.upsertTradeNote.mockRejectedValueOnce(conflictError(null));
    mount();
    await editAndSave("mine");

    fireEvent.click(await screen.findByRole("button", { name: "Overwrite with mine" }));

    await waitFor(() => expect(mocks.upsertTradeNote).toHaveBeenCalledTimes(2));
    expect(mocks.upsertTradeNote.mock.calls[1][1]).not.toHaveProperty("expected_updated_at");
  });
});
