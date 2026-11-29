import { readFileSync } from "node:fs";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import ReferralCard from "./ReferralCard";
import AnalyticsProvider from "../../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../../analytics/analyticsClient";
import { I18nProvider } from "../../i18n/I18nProvider";
import { legacyColorClassesIn } from "../../test/legacyClasses";
import { sourcePath } from "../../test/sourcePath";

const mocks = vi.hoisted(() => ({ fetchReferralInfo: vi.fn(), cloud: true }));

vi.mock("../../api", () => ({ fetchReferralInfo: mocks.fetchReferralInfo }));
// The edition flag is a build-time constant; a getter lets each test pick one.
vi.mock("@edition-manifest", () => ({
  get EDITION_REFERRALS() {
    return mocks.cloud;
  },
}));

const LINK = "https://portfyl.com/?ref=Ab3-xY_9";
const ENABLED = {
  enabled: true,
  code: "Ab3-xY_9",
  link: LINK,
  counts: { joined: 3, qualified: 2, rewarded: 1 },
  pending_rewards: 1,
  limit_per_year: 12,
};

function mount({ consent = "accepted" } = {}) {
  const adapter = createMemoryAdapter();
  const adapterFactory = () => adapter;
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const view = render(
    <QueryClientProvider client={client}>
      <I18nProvider>
        <AnalyticsProvider initialConsent={consent} adapterFactory={adapterFactory}>
          <ReferralCard />
        </AnalyticsProvider>
      </I18nProvider>
    </QueryClientProvider>,
  );
  return { ...view, adapter };
}

function stubClipboard(writeText) {
  Object.defineProperty(navigator, "clipboard", { value: writeText ? { writeText } : undefined, configurable: true });
}

beforeEach(() => {
  vi.clearAllMocks();
  mocks.cloud = true;
  stubClipboard(undefined);
});

describe("ReferralCard", () => {
  it("shows the personal link, the counts, the reward line and the yearly limit when the programme is on", async () => {
    mocks.fetchReferralInfo.mockResolvedValue(ENABLED);
    mount();

    expect(await screen.findByRole("heading", { name: "Recommend Portfyl" })).toBeInTheDocument();
    const link = screen.getByLabelText("Your personal link");
    expect(link).toHaveValue(LINK);
    expect(link).toHaveAttribute("readonly");
    expect(screen.getByText("Friends who joined: 3")).toBeInTheDocument();
    expect(screen.getByText("Rewards received: 1")).toBeInTheDocument();
    expect(screen.getByText(/pays their first invoice, you get a month of Pro/)).toBeInTheDocument();
    expect(screen.getByText(/up to 12 rewards per year/)).toBeInTheDocument();
    expect(screen.getByText(/never who joined/)).toBeInTheDocument();
  });

  it("promises nothing about money, credits or the length of the friend's trial", async () => {
    mocks.fetchReferralInfo.mockResolvedValue(ENABLED);
    const { container } = mount();
    await screen.findByRole("heading", { name: "Recommend Portfyl" });
    expect(container.textContent).not.toMatch(/trial|credit|cash|refund|€|\$|EUR|CZK|discount/i);
  });

  it("renders nothing when the programme is off", async () => {
    mocks.fetchReferralInfo.mockResolvedValue({ enabled: false });
    const { container } = mount();
    await waitFor(() => expect(mocks.fetchReferralInfo).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it("renders nothing, and no error, when the request fails", async () => {
    mocks.fetchReferralInfo.mockRejectedValue({ response: { status: 404 } });
    const { container } = mount();
    await waitFor(() => expect(mocks.fetchReferralInfo).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("renders nothing, and does not even ask the server, in the local edition", () => {
    mocks.cloud = false;
    const { container } = mount();
    expect(container).toBeEmptyDOMElement();
    expect(mocks.fetchReferralInfo).not.toHaveBeenCalled();
  });

  it("copies the link, announces it to screen readers and records the event without the link", async () => {
    mocks.fetchReferralInfo.mockResolvedValue(ENABLED);
    const writeText = vi.fn(() => Promise.resolve());
    stubClipboard(writeText);
    const { adapter } = mount();

    fireEvent.click(await screen.findByRole("button", { name: "Copy link" }));

    await waitFor(() => expect(writeText).toHaveBeenCalledWith(LINK));
    const status = await screen.findByRole("status");
    await waitFor(() => expect(status).toHaveTextContent("Copied"));
    expect(status).toHaveAttribute("aria-live", "polite");
    expect(adapter.events).toContainEqual(["referral_link_copied", {}]);
    const serialized = JSON.stringify(adapter.events);
    expect(serialized).not.toContain("Ab3-xY_9");
    expect(serialized).not.toContain("portfyl.com");
  });

  it("falls back to select-and-copy when there is no Clipboard API", async () => {
    mocks.fetchReferralInfo.mockResolvedValue(ENABLED);
    document.execCommand = vi.fn(() => true);
    const { adapter } = mount();

    fireEvent.click(await screen.findByRole("button", { name: "Copy link" }));

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Copied"));
    expect(document.execCommand).toHaveBeenCalledWith("copy");
    expect(adapter.events).toContainEqual(["referral_link_copied", {}]);
    delete document.execCommand;
  });

  it("says so, and records nothing, when copying is impossible", async () => {
    mocks.fetchReferralInfo.mockResolvedValue(ENABLED);
    stubClipboard(vi.fn(() => Promise.reject(new Error("denied"))));
    document.execCommand = vi.fn(() => false);
    const { adapter } = mount();

    fireEvent.click(await screen.findByRole("button", { name: "Copy link" }));

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(/Couldn't copy the link/));
    expect(adapter.events.map(([name]) => name)).not.toContain("referral_link_copied");
    delete document.execCommand;
  });

  it("uses design tokens only: no legacy colour classes, no hex colours, no text under 12px", async () => {
    const url = new URL("./ReferralCard.jsx", import.meta.url);
    const source = readFileSync(sourcePath(url), "utf8");
    expect(await legacyColorClassesIn(url)).toEqual([]);
    expect(source).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    expect(source).not.toMatch(/text-\[(?:[0-9]|1[01])px\]|text-\[0\./);
  });
});
