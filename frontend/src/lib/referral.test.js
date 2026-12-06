import {
  LEGACY_REFERRAL_STORAGE_KEY,
  captureReferralFromLocation,
  clearReferralCode,
  initReferralCapture,
  normalizeReferralCode,
  readReferralCode,
  referralFromSearch,
  rememberReferralCode,
} from "./referral";

// Everything a page can write to the device (ePrivacy art. 5(3)): the referral
// code must never be in any of it.
const deviceStorageDump = () =>
  JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie]);

afterEach(() => {
  clearReferralCode();
  localStorage.clear();
  sessionStorage.clear();
  vi.unstubAllEnvs();
  window.history.replaceState(null, "", "/");
  document.body.innerHTML = "";
});

describe("normalizeReferralCode", () => {
  it.each(["abc", "Ab3-xY_9", "A".repeat(64)])("accepts %s", (code) => {
    expect(normalizeReferralCode(code)).toBe(code);
  });

  it.each([null, undefined, "", " ", "a b", "a/b", "a.b", "<script>", "é", "A".repeat(65), 42, ["abc"]])(
    "drops %j",
    (value) => {
      expect(normalizeReferralCode(value)).toBeNull();
    },
  );

  it("reads ?ref= from search params and drops an invalid one", () => {
    expect(referralFromSearch(new URLSearchParams("ref=abc123"))).toBe("abc123");
    expect(referralFromSearch(new URLSearchParams("ref=a%20b"))).toBeNull();
    expect(referralFromSearch(new URLSearchParams(""))).toBeNull();
  });
});

describe("remembered code", () => {
  it("is held in memory and read back", () => {
    rememberReferralCode("abc123");
    expect(readReferralCode()).toBe("abc123");
  });

  it("is never written to localStorage, sessionStorage or a cookie", () => {
    rememberReferralCode("abc123");
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    expect(document.cookie).toBe("");
    expect(deviceStorageDump()).not.toContain("abc123");
  });

  it("never remembers an invalid code", () => {
    rememberReferralCode("not valid!");
    expect(readReferralCode()).toBeNull();
  });

  it("does not read anything from storage, even a legacy value", () => {
    localStorage.setItem(LEGACY_REFERRAL_STORAGE_KEY, JSON.stringify({ code: "abc123", savedAt: Date.now() }));
    expect(readReferralCode()).toBeNull();
  });

  it("is cleared by clearReferralCode", () => {
    rememberReferralCode("abc123");
    clearReferralCode();
    expect(readReferralCode()).toBeNull();
  });

  it("works with blocked storage and never calls the storage setters", () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    const getItem = vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    expect(() => rememberReferralCode("abc123")).not.toThrow();
    expect(readReferralCode()).toBe("abc123");
    expect(() => clearReferralCode()).not.toThrow();
    expect(setItem).not.toHaveBeenCalled();
    expect(getItem).not.toHaveBeenCalled();
    setItem.mockRestore();
    getItem.mockRestore();
  });

  it("is never written to a cookie", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    window.history.replaceState(null, "", "/?ref=abc123");
    captureReferralFromLocation();
    expect(document.cookie).not.toContain("abc123");
    expect(document.cookie).not.toMatch(/ref/i);
  });
});

describe("captureReferralFromLocation", () => {
  it("keeps a valid ?ref= in memory only in the cloud edition and removes it from the address bar", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    window.history.replaceState(null, "", "/en/?ref=Ab3-xY_9&utm_source=news#top");
    captureReferralFromLocation();
    expect(readReferralCode()).toBe("Ab3-xY_9");
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    expect(deviceStorageDump()).not.toContain("Ab3-xY_9");
    expect(window.location.search).toBe("?utm_source=news");
    expect(window.location.hash).toBe("#top");
  });

  it("silently drops an invalid ?ref= (nothing stored) and still cleans the URL", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    window.history.replaceState(null, "", "/?ref=%3Cscript%3E");
    captureReferralFromLocation();
    expect(readReferralCode()).toBeNull();
    expect(localStorage.length).toBe(0);
    expect(window.location.search).toBe("");
  });

  it("removes a stale value an older version stored, without storing anything", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    localStorage.setItem(LEGACY_REFERRAL_STORAGE_KEY, JSON.stringify({ code: "old123", savedAt: Date.now() }));
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    window.history.replaceState(null, "", "/?ref=abc123");
    captureReferralFromLocation();
    expect(localStorage.getItem(LEGACY_REFERRAL_STORAGE_KEY)).toBeNull();
    expect(setItem).not.toHaveBeenCalled();
    expect(readReferralCode()).toBe("abc123");
    setItem.mockRestore();
  });

  it("does nothing when there is no ?ref=", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    window.history.replaceState(null, "", "/?utm_source=news");
    captureReferralFromLocation();
    expect(localStorage.length).toBe(0);
    expect(window.location.search).toBe("?utm_source=news");
  });

  it("does nothing in the local edition", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "local");
    window.history.replaceState(null, "", "/?ref=abc123");
    captureReferralFromLocation();
    expect(readReferralCode()).toBeNull();
    expect(window.location.search).toBe("?ref=abc123");
  });
});

describe("the sign-up link carries the code to the app origin", () => {
  function addLink(href) {
    const anchor = document.createElement("a");
    anchor.href = href;
    anchor.textContent = "Start";
    document.body.append(anchor);
    return anchor;
  }

  it("adds ref= to a link to the app's /register page when it is used", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    rememberReferralCode("abc123");
    const stop = initReferralCapture();
    const link = addLink("https://app.portfyl.com/register?source=landing_hero&lang=cs");
    link.addEventListener("click", (event) => event.preventDefault());
    link.click();
    const url = new URL(link.href);
    expect(url.searchParams.get("ref")).toBe("abc123");
    expect(url.searchParams.get("source")).toBe("landing_hero");
    stop();
  });

  it("leaves other links, and links that already carry a ref, alone", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    rememberReferralCode("abc123");
    const stop = initReferralCapture();
    const login = addLink("https://app.portfyl.com/login");
    const other = addLink("https://example.com/register");
    const carried = addLink("https://app.portfyl.com/register?ref=other");
    for (const link of [login, other, carried]) {
      link.addEventListener("click", (event) => event.preventDefault());
      link.click();
    }
    expect(login.href).toBe("https://app.portfyl.com/login");
    expect(other.href).toBe("https://example.com/register");
    expect(carried.href).toBe("https://app.portfyl.com/register?ref=other");
    stop();
  });

  it("carries a code captured from the page's ?ref= onto the register link without storing it", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    window.history.replaceState(null, "", "/?ref=Ab3-xY_9");
    const stop = initReferralCapture();
    expect(window.location.search).toBe("");
    const link = addLink("https://app.portfyl.com/register");
    link.addEventListener("click", (event) => event.preventDefault());
    link.click();
    expect(new URL(link.href).searchParams.get("ref")).toBe("Ab3-xY_9");
    expect(deviceStorageDump()).not.toContain("Ab3-xY_9");
    stop();
  });

  it("adds nothing when no code is remembered", () => {
    vi.stubEnv("VITE_PORTFYL_EDITION", "cloud");
    const stop = initReferralCapture();
    const link = addLink("https://app.portfyl.com/register");
    link.addEventListener("click", (event) => event.preventDefault());
    link.click();
    expect(link.href).toBe("https://app.portfyl.com/register");
    stop();
  });
});
