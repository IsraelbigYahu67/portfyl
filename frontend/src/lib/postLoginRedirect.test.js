import { loginUrlFor, postLoginTarget, safeNextPath } from "./postLoginRedirect";

describe("safeNextPath", () => {
  it.each([
    "/settings?section=security",
    "/transactions?offset=50&limit=50",
    "/stock/AAPL",
    "/settings#top",
  ])("keeps %s", (path) => {
    expect(safeNextPath(path)).toBe(path);
  });

  it.each([
    "https://evil.example/settings",
    "//evil.example/settings",
    "/\\evil.example",
    "javascript:alert(1)",
    "settings",
    "",
    null,
    undefined,
    42,
    "/settings\n/x",
    "/%0d%0a",
  ])("rejects %j", (path) => {
    expect(safeNextPath(path)).toBeNull();
  });

  it.each(["/login", "/login?x=1", "/register", "/verify-email", "/forgot-password", "/auth/action", "/terms", "/", "/Login/"])(
    "rejects the public or sign-in page %s",
    (path) => {
      expect(safeNextPath(path)).toBeNull();
    },
  );

  it("rejects an address this build does not serve", () => {
    expect(safeNextPath("/nope/at/all")).toBeNull();
  });
});

describe("loginUrlFor", () => {
  it("carries the page in ?next=, encoded", () => {
    expect(loginUrlFor("/settings?section=security")).toBe("/login?next=%2Fsettings%3Fsection%3Dsecurity");
  });

  it("is plain /login when there is no page worth returning to", () => {
    expect(loginUrlFor("/login")).toBe("/login");
    expect(loginUrlFor("/")).toBe("/login");
    expect(loginUrlFor("//evil.example")).toBe("/login");
  });
});

describe("postLoginTarget", () => {
  it("uses ?next= when it is safe and the fallback otherwise", () => {
    expect(postLoginTarget(new URLSearchParams("next=%2Ftransactions"), "/dashboard")).toBe("/transactions");
    expect(postLoginTarget(new URLSearchParams("next=https%3A%2F%2Fevil.example"), "/dashboard")).toBe("/dashboard");
    expect(postLoginTarget(new URLSearchParams(""), "/dashboard")).toBe("/dashboard");
  });
});
