import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

import SessionsCard from "./SessionsCard";
import { I18nProvider } from "../../i18n/I18nProvider";
import { legacyColorClassesIn } from "../../test/legacyClasses";

const mocks = vi.hoisted(() => ({
  get: vi.fn(),
  del: vi.fn(),
  post: vi.fn(),
  logout: vi.fn(),
}));

vi.mock("../../api", () => ({ api: { get: mocks.get, delete: mocks.del, post: mocks.post } }));
vi.mock("../../auth/AuthProvider", () => ({ useAuth: () => ({ logout: mocks.logout }) }));

const hoursAgo = (hours) => new Date(Date.now() - hours * 3600 * 1000).toISOString();

const CURRENT = {
  id: "11111111-1111-4111-8111-111111111111",
  browser: "Chrome",
  os: "Windows",
  country: "CZ",
  created_at: hoursAgo(48),
  last_seen_at: hoursAgo(0.01),
  current: true,
};
const OTHER = {
  id: "22222222-2222-4222-8222-222222222222",
  browser: "Firefox",
  os: "macOS",
  country: "DE",
  created_at: hoursAgo(72),
  last_seen_at: hoursAgo(3),
  current: false,
};

function mount() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <I18nProvider initial="en">
        <SessionsCard />
      </I18nProvider>
    </QueryClientProvider>,
  );
}

const respond = (sessions) => mocks.get.mockResolvedValue({ data: { sessions } });

beforeEach(() => {
  vi.clearAllMocks();
  respond([CURRENT, OTHER]);
  mocks.del.mockResolvedValue({ status: 204 });
  mocks.post.mockResolvedValue({ data: { revoked: 1 } });
  mocks.logout.mockResolvedValue(undefined);
});

describe("SessionsCard", () => {
  it("lists each device with its country, last activity and a This device badge", async () => {
    mount();
    const list = await screen.findByRole("list", { name: "Signed-in devices" });
    const rows = within(list).getAllByRole("listitem");
    expect(rows).toHaveLength(2);

    expect(mocks.get).toHaveBeenCalledWith("/auth/sessions");
    expect(within(rows[0]).getByText("Chrome on Windows")).toBeInTheDocument();
    expect(within(rows[0]).getByText("This device")).toBeInTheDocument();
    expect(within(rows[0]).getByText("Czechia")).toBeInTheDocument();
    expect(within(rows[0]).getByRole("button", { name: /Sign out here/ })).toBeInTheDocument();

    expect(within(rows[1]).getByText("Firefox on macOS")).toBeInTheDocument();
    expect(within(rows[1]).queryByText("This device")).not.toBeInTheDocument();
    expect(within(rows[1]).getByText("Germany")).toBeInTheDocument();
    expect(within(rows[1]).getByText(/Last active .*3 hours ago/)).toBeInTheDocument();
    expect(within(rows[1]).getByRole("button", { name: "Sign out Firefox on macOS" })).toBeInTheDocument();
  });

  it("falls back for an Unknown browser, OS, device and a missing country", async () => {
    respond([
      { ...CURRENT, browser: "Unknown", os: "Windows", country: null },
      { ...OTHER, id: "a", browser: "Safari", os: "Unknown" },
      { ...OTHER, id: "b", browser: "Unknown", os: "Unknown" },
    ]);
    mount();
    expect(await screen.findByText("Windows")).toBeInTheDocument();
    expect(screen.getByText("Safari")).toBeInTheDocument();
    expect(screen.getByText("Unknown device")).toBeInTheDocument();
    expect(screen.getByText("Unknown location")).toBeInTheDocument();
    expect(screen.queryByText(/Unknown on|on Unknown/)).not.toBeInTheDocument();
  });

  it("signs out another device by id and refetches the list", async () => {
    // The first load has both devices; every refetch after the sign-out has one.
    mocks.get.mockResolvedValueOnce({ data: { sessions: [CURRENT, OTHER] } }).mockResolvedValue({ data: { sessions: [CURRENT] } });
    mount();
    fireEvent.click(await screen.findByRole("button", { name: "Sign out Firefox on macOS" }));

    await waitFor(() => expect(mocks.del).toHaveBeenCalledWith(`/auth/sessions/${OTHER.id}`));
    await waitFor(() => expect(mocks.get.mock.calls.length).toBeGreaterThan(1));
    await waitFor(() => expect(screen.queryByText("Firefox on macOS")).not.toBeInTheDocument());
    expect(mocks.logout).not.toHaveBeenCalled();
  });

  it("treats a 404 on sign out as already gone: refetches without an error", async () => {
    mocks.del.mockRejectedValue({ response: { status: 404, data: { code: "session_not_found" } } });
    mount();
    fireEvent.click(await screen.findByRole("button", { name: "Sign out Firefox on macOS" }));

    await waitFor(() => expect(mocks.get.mock.calls.length).toBeGreaterThan(1));
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("shows an error when signing out fails for another reason", async () => {
    mocks.del.mockRejectedValue({ response: { status: 500 } });
    mount();
    fireEvent.click(await screen.findByRole("button", { name: "Sign out Firefox on macOS" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("We couldn't sign that device out");
  });

  it("signs out this device with the normal log-out, which returns the user to sign-in", async () => {
    mount();
    fireEvent.click(await screen.findByRole("button", { name: /Sign out here/ }));

    await waitFor(() => expect(mocks.logout).toHaveBeenCalledTimes(1));
    expect(mocks.del).not.toHaveBeenCalled();
  });

  it("keeps the user signed in and says so when this device's log-out fails", async () => {
    mocks.logout.mockRejectedValue(new Error("network"));
    mount();
    fireEvent.click(await screen.findByRole("button", { name: /Sign out here/ }));

    expect(await screen.findByRole("alert")).toHaveTextContent("You are still signed in");
    expect(screen.getByRole("button", { name: /Sign out here/ })).toBeEnabled();
  });

  it("signs out all other devices and reports how many", async () => {
    mocks.post.mockResolvedValue({ data: { revoked: 3 } });
    mocks.get.mockResolvedValueOnce({ data: { sessions: [CURRENT, OTHER] } }).mockResolvedValue({ data: { sessions: [CURRENT] } });
    mount();
    fireEvent.click(await screen.findByRole("button", { name: "Sign out all other devices" }));

    await waitFor(() => expect(mocks.post).toHaveBeenCalledWith("/auth/sessions/revoke-others"));
    expect(await screen.findByRole("status")).toHaveTextContent("Signed out 3 other devices.");
    await waitFor(() => expect(mocks.get.mock.calls.length).toBeGreaterThan(1));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Sign out all other devices" })).not.toBeInTheDocument());
  });

  it("uses the singular for one device", async () => {
    mount();
    fireEvent.click(await screen.findByRole("button", { name: "Sign out all other devices" }));
    expect(await screen.findByText("Signed out 1 other device.")).toBeInTheDocument();
  });

  it("offers no sign-out-all button when this is the only session", async () => {
    respond([CURRENT]);
    mount();
    await screen.findByText("Chrome on Windows");
    expect(screen.queryByRole("button", { name: "Sign out all other devices" })).not.toBeInTheDocument();
  });

  it("shows a skeleton while loading", () => {
    mocks.get.mockReturnValue(new Promise(() => {}));
    mount();
    expect(screen.getByRole("status", { name: "Loading" })).toBeInTheDocument();
  });

  it("shows an error with a retry that loads the list again", async () => {
    mocks.get.mockRejectedValueOnce({ response: { status: 500 } });
    mount();
    expect(await screen.findByRole("alert")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("Chrome on Windows")).toBeInTheDocument();
    expect(mocks.get).toHaveBeenCalledTimes(2);
  });

  it("shows an empty state when the list is empty", async () => {
    respond([]);
    mount();
    expect(await screen.findByText("No signed-in devices found.")).toBeInTheDocument();
  });

  it("uses no legacy color classes", async () => {
    expect(await legacyColorClassesIn(new URL("./SessionsCard.jsx", import.meta.url))).toEqual([]);
  });
});
