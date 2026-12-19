import { act, render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import Login from "./Login";
import Register from "./Register";
import ForgotPassword from "./ForgotPassword";
import { TRACKER_HOME } from "../lib/routes";
import AnalyticsProvider from "../analytics/AnalyticsProvider";
import { createMemoryAdapter } from "../analytics/analyticsClient";
import { clearReferralCode, readReferralCode, rememberReferralCode } from "../lib/referral";

const authMocks = vi.hoisted(() => ({
  loginWithIdToken: vi.fn(() => Promise.resolve({})),
}));
// Only the sign-up acceptance call is replaced; the rest of api.js stays real.
const apiMocks = vi.hoisted(() => ({
  recordSignupAcceptance: vi.fn(() => Promise.resolve({ status: "recorded" })),
}));
vi.mock("../api", async (importOriginal) => ({
  ...(await importOriginal()),
  recordSignupAcceptance: apiMocks.recordSignupAcceptance,
}));

vi.mock("../auth/AuthProvider", () => ({
  useAuth: () => ({ loginWithIdToken: authMocks.loginWithIdToken }),
}));

const firebaseMocks = vi.hoisted(() => ({
  signInWithEmailPassword: vi.fn(),
  registerWithEmailPassword: vi.fn(),
  deleteFirebaseUser: vi.fn(() => Promise.resolve()),
  getCurrentFirebaseUser: vi.fn(() => null),
  getIdToken: vi.fn(() => Promise.resolve("id-token-123")),
  mapFirebaseAuthError: vi.fn((err) => err?.code || "Something went wrong. Please try again."),
  isGoogleSignInEnabled: vi.fn(() => false),
  prepareGoogleSignIn: vi.fn(() => Promise.resolve()),
  signInWithGoogle: vi.fn(),
}));
vi.mock("../auth/firebase", () => firebaseMocks);

const authEmailMocks = vi.hoisted(() => ({
  sendPasswordReset: vi.fn(() => Promise.resolve()),
  sendVerificationEmail: vi.fn(() => Promise.resolve()),
}));
vi.mock("../auth/authEmail", () => authEmailMocks);

afterEach(() => {
  clearReferralCode();
  localStorage.clear();
  sessionStorage.clear();
});

function renderAt(path, { initialConsent = "accepted" } = {}) {
  const adapter = createMemoryAdapter();
  // Stable reference across the test's lifetime: an inline arrow here would
  // cause AnalyticsProvider to reset on every rerender (its effect depends on
  // [consent, adapterFactory]).
  const adapterFactory = () => adapter;
  const result = render(
    <MemoryRouter initialEntries={[path]}>
      <AnalyticsProvider initialConsent={initialConsent} adapterFactory={adapterFactory}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/verify-email" element={<div>Verify email page</div>} />
          <Route path={TRACKER_HOME} element={<div>Home</div>} />
          <Route path="/transactions" element={<div>Transactions page</div>} />
        </Routes>
      </AnalyticsProvider>
    </MemoryRouter>
  );
  return { ...result, adapter };
}

describe("Register", () => {
  beforeEach(() => vi.clearAllMocks());

  it("requires the 18+ and Terms/Privacy confirmation before any sign-up path is enabled", () => {
    renderAt("/register");
    expect(screen.getByRole("button", { name: /create account/i })).toBeDisabled();
    const terms = screen.getByRole("link", { name: /terms of service/i });
    const privacy = screen.getByRole("link", { name: /privacy policy/i });
    expect(terms).toHaveAttribute("href", expect.stringMatching(/^\/terms\?lang=/));
    expect(privacy).toHaveAttribute("href", expect.stringMatching(/^\/privacy\?lang=/));
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    expect(screen.getByRole("button", { name: /create account/i })).toBeEnabled();
  });

  it("sends a verification e-mail and navigates to /verify-email", async () => {
    const fakeUser = { email: "new@example.com" };
    firebaseMocks.registerWithEmailPassword.mockResolvedValueOnce(fakeUser);

    renderAt("/register");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() =>
      expect(firebaseMocks.registerWithEmailPassword).toHaveBeenCalledWith("new@example.com", "s3cret!123")
    );
    await waitFor(() => expect(authEmailMocks.sendVerificationEmail).toHaveBeenCalledWith(fakeUser));
    expect(await screen.findByText("Verify email page")).toBeInTheDocument();
  });

  it("records the Terms acceptance with the new Firebase user's ID token before the verification e-mail", async () => {
    const fakeUser = { email: "new@example.com" };
    firebaseMocks.registerWithEmailPassword.mockResolvedValueOnce(fakeUser);
    const order = [];
    apiMocks.recordSignupAcceptance.mockImplementationOnce(() => {
      order.push("acceptance");
      return Promise.resolve({ status: "recorded" });
    });
    authEmailMocks.sendVerificationEmail.mockImplementationOnce(() => {
      order.push("verification");
      return Promise.resolve();
    });

    renderAt("/register");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByText("Verify email page")).toBeInTheDocument();
    expect(firebaseMocks.getIdToken).toHaveBeenCalledWith(fakeUser);
    // Only the token is sent: versions and time are the server's to decide.
    expect(apiMocks.recordSignupAcceptance).toHaveBeenCalledTimes(1);
    expect(apiMocks.recordSignupAcceptance).toHaveBeenCalledWith("id-token-123");
    expect(order).toEqual(["acceptance", "verification"]);
  });

  it("does not record an acceptance when the form is refused before sign-up", async () => {
    renderAt("/register");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "short" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/at least 8/i);
    expect(apiMocks.recordSignupAcceptance).not.toHaveBeenCalled();
  });

  function fillAndSubmit() {
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));
  }

  it("deletes the just-created Firebase user when the acceptance cannot be recorded, so the person can simply try again", async () => {
    const firstUser = { email: "new@example.com", id: 1 };
    const secondUser = { email: "new@example.com", id: 2 };
    firebaseMocks.registerWithEmailPassword
      .mockResolvedValueOnce(firstUser)
      .mockResolvedValueOnce(secondUser);
    apiMocks.recordSignupAcceptance.mockRejectedValueOnce(new Error("network"));

    renderAt("/register");
    fillAndSubmit();

    expect(await screen.findByRole("alert")).toHaveTextContent("Something went wrong");
    expect(firebaseMocks.deleteFirebaseUser).toHaveBeenCalledTimes(1);
    expect(firebaseMocks.deleteFirebaseUser).toHaveBeenCalledWith(firstUser);
    expect(authEmailMocks.sendVerificationEmail).not.toHaveBeenCalled();
    expect(screen.queryByText("Verify email page")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByText("Verify email page")).toBeInTheDocument();
    // The deleted user is gone, so the retry registers from scratch.
    expect(firebaseMocks.registerWithEmailPassword).toHaveBeenCalledTimes(2);
    expect(authEmailMocks.sendVerificationEmail).toHaveBeenCalledWith(secondUser);
    expect(apiMocks.recordSignupAcceptance).toHaveBeenCalledTimes(2);
    firebaseMocks.registerWithEmailPassword.mockReset();
  });

  it("still shows the error when deleting the Firebase user fails too, and a retry reuses that user", async () => {
    const fakeUser = { email: "new@example.com" };
    firebaseMocks.registerWithEmailPassword.mockResolvedValue(fakeUser);
    apiMocks.recordSignupAcceptance.mockRejectedValueOnce(new Error("network"));
    firebaseMocks.deleteFirebaseUser.mockRejectedValueOnce({ code: "auth/requires-recent-login" });

    renderAt("/register");
    fillAndSubmit();

    expect(await screen.findByRole("alert")).toHaveTextContent("Something went wrong");
    expect(firebaseMocks.deleteFirebaseUser).toHaveBeenCalledTimes(1);
    expect(screen.queryByText("Verify email page")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByText("Verify email page")).toBeInTheDocument();
    expect(firebaseMocks.registerWithEmailPassword).toHaveBeenCalledTimes(1);
    firebaseMocks.registerWithEmailPassword.mockReset();
  });

  it("does not delete the Firebase user when the failure is after the acceptance was recorded", async () => {
    const fakeUser = { email: "new@example.com" };
    firebaseMocks.registerWithEmailPassword.mockResolvedValueOnce(fakeUser);
    authEmailMocks.sendVerificationEmail.mockRejectedValueOnce(new Error("mail down"));

    renderAt("/register");
    fillAndSubmit();

    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(apiMocks.recordSignupAcceptance).toHaveBeenCalledTimes(1);
    expect(firebaseMocks.deleteFirebaseUser).not.toHaveBeenCalled();
  });

  it("shows an error and does not navigate when passwords don't match", async () => {
    renderAt("/register");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "different!123" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/don't match/i);
    expect(firebaseMocks.registerWithEmailPassword).not.toHaveBeenCalled();
  });

  it("captures signup_started with source_surface=direct when there is no ?source param", async () => {
    const { adapter } = renderAt("/register");
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_started", { source_surface: "direct", language: "en" }])
    );
  });

  it("captures signup_started with source_surface=landing_broker_check for that ?source, and never forwards other params", async () => {
    const { adapter } = renderAt("/register?source=landing_broker_check&utm_source=evil&foo=bar");
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_started", { source_surface: "landing_broker_check", language: "en" }])
    );
    const [, properties] = adapter.events.find(([name]) => name === "signup_started");
    expect(Object.keys(properties).sort()).toEqual(["language", "source_surface"]);
  });

  it("attributes a registration that came with ?ref= to the referral, holds the code in memory only and never sends it to analytics", async () => {
    const { adapter } = renderAt("/register?source=landing_broker_check&ref=Ab3-xY_9");
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_started", { source_surface: "referral", language: "en" }])
    );
    expect(readReferralCode()).toBe("Ab3-xY_9");
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    expect(JSON.stringify(adapter.events)).not.toContain("Ab3-xY_9");
  });

  it("uses a code held in memory from the first page for the signup events", async () => {
    rememberReferralCode("abc123");
    const { adapter } = renderAt("/register");
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_started", { source_surface: "referral", language: "en" }])
    );
  });

  it("silently drops an invalid ?ref= (no referral surface, nothing stored)", async () => {
    const { adapter } = renderAt("/register?ref=%3Cscript%3E");
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_started", { source_surface: "direct", language: "en" }])
    );
    expect(readReferralCode()).toBeNull();
    expect(localStorage.length).toBe(0);
  });

  it("captures signup_completed with source_surface=referral for a password sign-up that came with ?ref=", async () => {
    firebaseMocks.registerWithEmailPassword.mockResolvedValueOnce({ email: "new@example.com" });
    const { adapter } = renderAt("/register?ref=abc123");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_completed", { source_surface: "referral", auth_method: "password" }])
    );
  });

  it("falls back to direct for ?source=demo: the public /demo is retired", async () => {
    const { adapter } = renderAt("/register?source=demo");
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_started", { source_surface: "direct", language: "en" }])
    );
    expect(JSON.stringify(adapter.events)).not.toContain('"demo"');
  });

  it("falls back to direct for an unrecognized ?source value", async () => {
    const { adapter } = renderAt("/register?source=malicious");
    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_started", { source_surface: "direct", language: "en" }])
    );
  });

  it("captures signup_completed with source_surface and auth_method only, after registration succeeds and before navigation", async () => {
    const fakeUser = { email: "new@example.com" };
    firebaseMocks.registerWithEmailPassword.mockResolvedValueOnce(fakeUser);

    const { adapter } = renderAt("/register?source=landing_broker_check");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() =>
      expect(adapter.events).toContainEqual(["signup_completed", { source_surface: "landing_broker_check", auth_method: "password" }])
    );
    expect(await screen.findByText("Verify email page")).toBeInTheDocument();

    const serialized = JSON.stringify(adapter.events);
    expect(serialized).not.toMatch(/new@example\.com/);
  });

  it("does not capture signup_completed when registration fails", async () => {
    firebaseMocks.registerWithEmailPassword.mockRejectedValueOnce({ code: "auth/email-already-in-use" });

    const { adapter } = renderAt("/register");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "taken@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(adapter.events.map(([name]) => name)).not.toContain("signup_completed");
  });
});

describe("Login", () => {
  beforeEach(() => vi.clearAllMocks());

  it("links to the Terms of Service and the Privacy Policy under the sign-in controls", () => {
    renderAt("/login");

    expect(screen.getByRole("link", { name: /terms of service/i })).toHaveAttribute("href", "/terms?lang=en");
    expect(screen.getByRole("link", { name: /privacy policy/i })).toHaveAttribute("href", "/privacy?lang=en");
  });

  it("shows verification instructions for an unverified account and does not log in", async () => {
    firebaseMocks.signInWithEmailPassword.mockResolvedValueOnce({
      email: "x@example.com",
      emailVerified: false,
    });

    renderAt("/login");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "x@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("button", { name: /log in/i }));

    expect(await screen.findByText(/verify your e-mail/i)).toBeInTheDocument();
    expect(authMocks.loginWithIdToken).not.toHaveBeenCalled();
  });

  it("exchanges the ID token and navigates home for a verified login", async () => {
    firebaseMocks.signInWithEmailPassword.mockResolvedValueOnce({
      email: "x@example.com",
      emailVerified: true,
    });

    renderAt("/login");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "x@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("button", { name: /log in/i }));

    await waitFor(() => expect(authMocks.loginWithIdToken).toHaveBeenCalledWith("id-token-123"));
    expect(await screen.findByText("Home")).toBeInTheDocument();
  });

  async function submitLogin() {
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "x@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("button", { name: /log in/i }));
  }

  it("returns to the page the visitor was on (?next=) after logging in", async () => {
    firebaseMocks.signInWithEmailPassword.mockResolvedValueOnce({ email: "x@example.com", emailVerified: true });

    renderAt("/login?next=%2Ftransactions");
    await submitLogin();

    expect(await screen.findByText("Transactions page")).toBeInTheDocument();
  });

  it("ignores a ?next= that points outside the app", async () => {
    firebaseMocks.signInWithEmailPassword.mockResolvedValueOnce({ email: "x@example.com", emailVerified: true });

    renderAt("/login?next=https%3A%2F%2Fother.example%2F");
    await submitLogin();

    expect(await screen.findByText("Home")).toBeInTheDocument();
  });

  it("marks both fields invalid for a wrong e-mail/password pair, with one message", async () => {
    firebaseMocks.signInWithEmailPassword.mockRejectedValueOnce({ code: "auth/invalid-credential" });

    renderAt("/login");
    await submitLogin();

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("auth/invalid-credential");
    for (const field of [screen.getByLabelText(/e-mail/i), screen.getByLabelText(/^password$/i)]) {
      expect(field).toHaveAttribute("aria-invalid", "true");
      expect(field.getAttribute("aria-describedby")).toBe(alert.id);
    }
  });

  it("puts an invalid e-mail message at the e-mail field only", async () => {
    firebaseMocks.signInWithEmailPassword.mockRejectedValueOnce({ code: "auth/invalid-email" });

    renderAt("/login");
    await submitLogin();

    await screen.findByRole("alert");
    expect(screen.getByLabelText(/e-mail/i)).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByLabelText(/^password$/i)).not.toHaveAttribute("aria-invalid");
  });

  it("explains when the verified e-mail has no private-beta invitation", async () => {
    firebaseMocks.signInWithEmailPassword.mockResolvedValueOnce({
      email: "outsider@example.com",
      emailVerified: true,
    });
    authMocks.loginWithIdToken.mockRejectedValueOnce({
      response: { status: 403, data: { code: "beta_access_required" } },
    });
    firebaseMocks.mapFirebaseAuthError.mockImplementationOnce(
      () => "This e-mail does not have an active Portfyl private beta invitation."
    );

    renderAt("/login");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "outsider@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "s3cret!123" } });
    fireEvent.click(screen.getByRole("button", { name: /log in/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/private beta invitation/i);
  });
});

describe("Register field errors", () => {
  beforeEach(() => vi.clearAllMocks());

  function fill({ password, confirm }) {
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: password } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: confirm } });
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));
  }

  it("shows a too-short password at the password field", async () => {
    renderAt("/register");
    fill({ password: "short", confirm: "short" });

    expect(await screen.findByRole("alert")).toHaveTextContent(/at least 8 characters/i);
    expect(screen.getByLabelText(/^password$/i)).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByLabelText(/confirm password/i)).not.toHaveAttribute("aria-invalid");
  });

  it("shows a mismatch at the confirmation field", async () => {
    renderAt("/register");
    fill({ password: "s3cret!123", confirm: "different!1" });

    expect(await screen.findByRole("alert")).toHaveTextContent(/don't match/i);
    expect(screen.getByLabelText(/confirm password/i)).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByLabelText(/^password$/i)).not.toHaveAttribute("aria-invalid");
  });

  it("shows an already-registered e-mail at the e-mail field", async () => {
    firebaseMocks.registerWithEmailPassword.mockRejectedValueOnce({ code: "auth/email-already-in-use" });
    renderAt("/register");
    fill({ password: "s3cret!123", confirm: "s3cret!123" });

    expect(await screen.findByRole("alert")).toHaveTextContent("auth/email-already-in-use");
    expect(screen.getByLabelText(/e-mail/i)).toHaveAttribute("aria-invalid", "true");
  });
});

// Google is contacted only by the click itself. jsdom has no user activation,
// so each test declares it live, as it is right after a real click.
function clickGoogle() {
  fireEvent.click(screen.getByRole("button", { name: /continue with google/i }));
}

describe("Continue with Google", () => {
  const googleUser = { email: "person@gmail.com", emailVerified: true };

  beforeEach(() => {
    vi.clearAllMocks();
    firebaseMocks.isGoogleSignInEnabled.mockReturnValue(true);
    Object.defineProperty(navigator, "userActivation", { value: { isActive: true }, configurable: true });
    firebaseMocks.signInWithGoogle.mockResolvedValue(googleUser);
    authMocks.loginWithIdToken.mockResolvedValue({ account_created: false });
  });

  afterEach(() => {
    delete navigator.userActivation;
    firebaseMocks.isGoogleSignInEnabled.mockReturnValue(false);
    firebaseMocks.signInWithGoogle.mockReset();
    authMocks.loginWithIdToken.mockReset().mockImplementation(() => Promise.resolve({}));
  });

  it.each(["/login", "/register"])("is hidden on %s unless the build enables it", (path) => {
    firebaseMocks.isGoogleSignInEnabled.mockReturnValue(false);
    renderAt(path);
    expect(screen.queryByRole("button", { name: /continue with google/i })).not.toBeInTheDocument();
  });

  it.each(["/login", "/register"])("does not contact Google just because %s is displayed", async (path) => {
    renderAt(path);
    expect(screen.getByRole("button", { name: /continue with google/i })).toBeInTheDocument();
    await act(async () => {});
    expect(firebaseMocks.prepareGoogleSignIn).not.toHaveBeenCalled();
  });

  it.each(["/login", "/register"])("does not contact Google on hover or focus on %s", async (path) => {
    renderAt(path);
    if (path === "/register") fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    const button = screen.getByRole("button", { name: /continue with google/i });
    await act(async () => {
      fireEvent.pointerEnter(button);
      fireEvent.focus(button);
    });
    expect(firebaseMocks.prepareGoogleSignIn).not.toHaveBeenCalled();
  });

  it.each(["/login", "/register"])("prepares Google on the click on %s", async (path) => {
    renderAt(path);
    if (path === "/register") fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    clickGoogle();
    await waitFor(() => expect(firebaseMocks.prepareGoogleSignIn).toHaveBeenCalledTimes(1));
  });

  it("logs a returning Google user in and goes home without a signup event", async () => {
    const { adapter } = renderAt("/login");
    clickGoogle();

    await waitFor(() => expect(firebaseMocks.getIdToken).toHaveBeenCalledWith(googleUser));
    expect(authMocks.loginWithIdToken).toHaveBeenCalledWith("id-token-123");
    expect(await screen.findByText("Home")).toBeInTheDocument();
    expect(adapter.events.map(([name]) => name)).not.toContain("signup_completed");
  });

  it("sends the Terms acceptance flag with a first Google sign-in from /register, and nothing else about it", async () => {
    authMocks.loginWithIdToken.mockResolvedValue({ account_created: true });

    renderAt("/register");
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    clickGoogle();

    expect(await screen.findByText("Home")).toBeInTheDocument();
    expect(authMocks.loginWithIdToken).toHaveBeenCalledWith("id-token-123", { termsAccepted: true });
  });

  it("sends the Google user from /login to /register when the server needs the Terms confirmation", async () => {
    authMocks.loginWithIdToken.mockRejectedValue({
      response: { status: 400, data: { code: "terms_acceptance_required" } },
    });

    renderAt("/login");
    clickGoogle();

    expect(await screen.findByRole("checkbox", { name: /18 or older/i })).toBeInTheDocument();
    expect(authMocks.loginWithIdToken).toHaveBeenCalledWith("id-token-123");
    expect(screen.getByRole("alert")).toHaveTextContent(/18 or older and accept the Terms of Service/i);
    expect(screen.queryByText("Home")).not.toBeInTheDocument();
  });

  it("records a first Google sign-in as a signup and skips e-mail verification", async () => {
    authMocks.loginWithIdToken.mockResolvedValue({ account_created: true });

    const { adapter } = renderAt("/register?source=landing_broker_check");
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    clickGoogle();

    expect(await screen.findByText("Home")).toBeInTheDocument();
    expect(adapter.events).toContainEqual(["signup_completed", { source_surface: "landing_broker_check", auth_method: "google" }]);
    expect(authEmailMocks.sendVerificationEmail).not.toHaveBeenCalled();
    expect(JSON.stringify(adapter.events)).not.toMatch(/person@gmail\.com/);
  });

  it("does nothing when the Google popup is dismissed", async () => {
    firebaseMocks.signInWithGoogle.mockResolvedValue(null);

    renderAt("/login");
    const button = screen.getByRole("button", { name: /continue with google/i });
    clickGoogle();

    await waitFor(() => expect(button).not.toBeDisabled());
    expect(authMocks.loginWithIdToken).not.toHaveBeenCalled();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("explains a rejected Google sign-in and stays on the page", async () => {
    authMocks.loginWithIdToken.mockRejectedValue({
      response: { status: 403, data: { code: "beta_access_required" } },
    });
    firebaseMocks.mapFirebaseAuthError.mockImplementationOnce(
      () => "This e-mail does not have an active Portfyl private beta invitation."
    );

    renderAt("/register");
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/i }));
    clickGoogle();

    expect(await screen.findByRole("alert")).toHaveTextContent(/private beta invitation/i);
    expect(screen.queryByText("Home")).not.toBeInTheDocument();
  });

  it("shows popup failures such as a blocked window", async () => {
    firebaseMocks.signInWithGoogle.mockRejectedValue({ code: "auth/popup-blocked" });

    renderAt("/login");
    clickGoogle();

    expect(await screen.findByRole("alert")).toHaveTextContent("auth/popup-blocked");
    expect(authMocks.loginWithIdToken).not.toHaveBeenCalled();
  });
});

describe("ForgotPassword", () => {
  beforeEach(() => vi.clearAllMocks());

  it("always shows a neutral success message when the reset call succeeds", async () => {
    renderAt("/forgot-password");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "real@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: /send reset link/i }));

    expect(await screen.findByText(/if an account exists/i)).toBeInTheDocument();
    expect(authEmailMocks.sendPasswordReset).toHaveBeenCalledWith("real@example.com");
  });

  it("shows the same neutral success message even when the reset call fails", async () => {
    authEmailMocks.sendPasswordReset.mockRejectedValueOnce({ code: "auth/user-not-found" });

    renderAt("/forgot-password");
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: "ghost@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: /send reset link/i }));

    expect(await screen.findByText(/if an account exists/i)).toBeInTheDocument();
  });
});
