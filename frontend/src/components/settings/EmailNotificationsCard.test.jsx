import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

import EmailNotificationsCard from "./EmailNotificationsCard";
import { I18nProvider } from "../../i18n/I18nProvider";
import { legacyColorClassesIn } from "../../test/legacyClasses";

const mocks = vi.hoisted(() => ({ fetchPrefs: vi.fn(), updatePrefs: vi.fn() }));

vi.mock("../../api", () => ({
  fetchEmailPreferences: mocks.fetchPrefs,
  updateEmailPreferences: mocks.updatePrefs,
}));

function mount(language = "en") {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <I18nProvider initial={language}>
        <EmailNotificationsCard />
      </I18nProvider>
    </QueryClientProvider>,
  );
}

const LIFECYCLE = "Getting-started tips and reminders";
const UPDATES = "Product updates";

beforeEach(() => {
  vi.clearAllMocks();
  mocks.fetchPrefs.mockResolvedValue({ lifecycle_emails: false, product_updates: false });
  mocks.updatePrefs.mockImplementation((body) => Promise.resolve(body));
});

describe("EmailNotificationsCard", () => {
  it("shows both optional switches off by default", async () => {
    mount();
    const lifecycle = await screen.findByRole("switch", { name: LIFECYCLE });
    const updates = screen.getByRole("switch", { name: UPDATES });
    expect(lifecycle).toHaveAttribute("aria-checked", "false");
    expect(updates).toHaveAttribute("aria-checked", "false");
    expect(mocks.fetchPrefs).toHaveBeenCalledTimes(1);
  });

  it("reflects the stored values", async () => {
    mocks.fetchPrefs.mockResolvedValue({ lifecycle_emails: true, product_updates: false });
    mount();
    expect(await screen.findByRole("switch", { name: LIFECYCLE })).toHaveAttribute("aria-checked", "true");
    expect(screen.getByRole("switch", { name: UPDATES })).toHaveAttribute("aria-checked", "false");
  });

  it("lists the mandatory notices as read-only information, without a switch", async () => {
    mount();
    await screen.findByRole("switch", { name: LIFECYCLE });
    const list = screen.getByRole("list", { name: "Always sent" });
    const items = within(list).getAllByRole("listitem");
    expect(items).toHaveLength(3);
    expect(within(list).queryByRole("switch")).not.toBeInTheDocument();
    expect(screen.getAllByRole("switch")).toHaveLength(2);
    expect(list).toHaveTextContent(/security/i);
    expect(list).toHaveTextContent(/billing/i);
    expect(list).toHaveTextContent(/account/i);
  });

  it("saves the full pair when one switch is turned on and confirms it", async () => {
    mount();
    fireEvent.click(await screen.findByRole("switch", { name: UPDATES }));
    await waitFor(() => expect(mocks.updatePrefs).toHaveBeenCalledWith({ lifecycle_emails: false, product_updates: true }));
    expect(await screen.findByText("Saved.")).toBeInTheDocument();
    expect(screen.getByRole("switch", { name: UPDATES })).toHaveAttribute("aria-checked", "true");
    expect(screen.getByRole("switch", { name: LIFECYCLE })).toHaveAttribute("aria-checked", "false");
  });

  it("switches when the text of the row is clicked, not only the pill", async () => {
    mount();
    await screen.findByRole("switch", { name: UPDATES });
    fireEvent.click(screen.getByText("News about new features and improvements."));
    await waitFor(() => expect(mocks.updatePrefs).toHaveBeenCalledWith({ lifecycle_emails: false, product_updates: true }));
    expect(await screen.findByText("Saved.")).toBeInTheDocument();
    expect(screen.getByRole("switch", { name: UPDATES })).toHaveAttribute("aria-checked", "true");
    expect(screen.getByRole("switch", { name: LIFECYCLE })).toHaveAttribute("aria-checked", "false");
  });

  it("counts a click on the pill itself once, even though the row is a label", async () => {
    mount();
    fireEvent.click(await screen.findByRole("switch", { name: UPDATES }));
    await screen.findByText("Saved.");
    expect(mocks.updatePrefs).toHaveBeenCalledTimes(1);
  });

  it("sends both values on the second change too", async () => {
    mount();
    fireEvent.click(await screen.findByRole("switch", { name: UPDATES }));
    await screen.findByText("Saved.");
    fireEvent.click(screen.getByRole("switch", { name: LIFECYCLE }));
    await waitFor(() => expect(mocks.updatePrefs).toHaveBeenLastCalledWith({ lifecycle_emails: true, product_updates: true }));
  });

  it("shows a saving state and blocks the switches while a save is in flight", async () => {
    let finish;
    mocks.updatePrefs.mockImplementation((body) => new Promise((resolve) => { finish = () => resolve(body); }));
    mount();
    fireEvent.click(await screen.findByRole("switch", { name: LIFECYCLE }));
    expect(await screen.findByText("Saving…")).toBeInTheDocument();
    // Optimistic while saving, but locked so a second click cannot race the first.
    expect(screen.getByRole("switch", { name: LIFECYCLE })).toHaveAttribute("aria-checked", "true");
    expect(screen.getByRole("switch", { name: LIFECYCLE })).toBeDisabled();
    expect(screen.getByRole("switch", { name: UPDATES })).toBeDisabled();
    finish();
    expect(await screen.findByText("Saved.")).toBeInTheDocument();
    expect(screen.getByRole("switch", { name: LIFECYCLE })).not.toBeDisabled();
  });

  it("rolls the switch back and shows an error when saving fails", async () => {
    mocks.updatePrefs.mockRejectedValue(new Error("boom"));
    mount();
    fireEvent.click(await screen.findByRole("switch", { name: LIFECYCLE }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("We couldn't save your e-mail settings. Please try again.");
    expect(screen.getByRole("switch", { name: LIFECYCLE })).toHaveAttribute("aria-checked", "false");
    expect(screen.queryByText("Saved.")).not.toBeInTheDocument();
  });

  it("shows an error with retry when the settings cannot be loaded", async () => {
    mocks.fetchPrefs.mockRejectedValueOnce(new Error("down"));
    mount();
    const alert = await screen.findByRole("alert");
    fireEvent.click(within(alert).getByRole("button", { name: "Retry" }));
    expect(await screen.findByRole("switch", { name: LIFECYCLE })).toBeInTheDocument();
    expect(mocks.fetchPrefs).toHaveBeenCalledTimes(2);
  });

  it("is translated: Czech labels replace the English ones", async () => {
    mount("cs");
    expect(await screen.findByRole("switch", { name: "Úvodní tipy a připomínky" })).toBeInTheDocument();
    expect(screen.getByRole("switch", { name: "Novinky o produktu" })).toBeInTheDocument();
    expect(screen.getByRole("list", { name: "Vždy odesíláme" })).toBeInTheDocument();
    expect(screen.queryByText(LIFECYCLE)).not.toBeInTheDocument();
  });

  it("uses theme tokens, not legacy colour classes", async () => {
    expect(await legacyColorClassesIn(new URL("./EmailNotificationsCard.jsx", import.meta.url))).toEqual([]);
  });
});
