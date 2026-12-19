import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import GoogleSignInButton from "./GoogleSignInButton";

const mocks = vi.hoisted(() => ({
  prepareGoogleSignIn: vi.fn(),
  signInWithGoogle: vi.fn(),
  getIdToken: vi.fn(),
  mapFirebaseAuthError: vi.fn((err) => err?.code || "Something went wrong. Please try again."),
  loginWithIdToken: vi.fn(),
}));

vi.mock("../../auth/firebase", () => ({
  prepareGoogleSignIn: mocks.prepareGoogleSignIn,
  signInWithGoogle: mocks.signInWithGoogle,
  getIdToken: mocks.getIdToken,
  mapFirebaseAuthError: mocks.mapFirebaseAuthError,
}));
vi.mock("../../auth/AuthProvider", () => ({
  useAuth: () => ({ loginWithIdToken: mocks.loginWithIdToken }),
}));
vi.mock("../../analytics/AnalyticsProvider", () => ({
  useAnalytics: () => ({ capture: vi.fn() }),
}));

const GOOGLE_USER = { email: "person@gmail.com" };

// The hand-made promise lets a test decide when "Google's script" arrives.
function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

function setUserActivation(isActive) {
  Object.defineProperty(navigator, "userActivation", { value: { isActive }, configurable: true });
}

function renderButton(props = {}) {
  render(
    <MemoryRouter>
      <GoogleSignInButton {...props} />
    </MemoryRouter>,
  );
  return screen.getByRole("button");
}

beforeEach(() => {
  vi.clearAllMocks();
  mocks.prepareGoogleSignIn.mockImplementation(() => Promise.resolve());
  mocks.signInWithGoogle.mockResolvedValue(GOOGLE_USER);
  mocks.getIdToken.mockResolvedValue("id-token");
  mocks.loginWithIdToken.mockResolvedValue({});
  setUserActivation(true);
});

afterEach(() => {
  delete navigator.userActivation;
});

describe("GoogleSignInButton: no contact with Google before the click", () => {
  it("does not prepare Google when it is only rendered", async () => {
    renderButton();
    await act(async () => {});
    expect(mocks.prepareGoogleSignIn).not.toHaveBeenCalled();
    expect(mocks.signInWithGoogle).not.toHaveBeenCalled();
  });

  it("does not prepare Google for a disabled button (e.g. Terms box not ticked yet)", async () => {
    const button = renderButton({ disabled: true });
    await act(async () => {
      fireEvent.pointerEnter(button);
      fireEvent.focus(button);
      fireEvent.click(button);
    });
    expect(mocks.prepareGoogleSignIn).not.toHaveBeenCalled();
  });

  it("does_not_load_script_on_hover: hover, focus and press alone never prepare Google", async () => {
    const button = renderButton();
    await act(async () => {
      fireEvent.pointerEnter(button);
      fireEvent.mouseEnter(button);
      fireEvent.focus(button);
      fireEvent.pointerDown(button);
      fireEvent.touchStart(button);
    });
    expect(mocks.prepareGoogleSignIn).not.toHaveBeenCalled();
    expect(mocks.signInWithGoogle).not.toHaveBeenCalled();
  });
});

describe("GoogleSignInButton: click", () => {
  it("loads_script_on_click: the first click prepares Google and opens the popup while the activation is live", async () => {
    const script = deferred();
    mocks.prepareGoogleSignIn.mockReturnValue(script.promise);
    const button = renderButton();

    fireEvent.click(button);
    expect(mocks.prepareGoogleSignIn).toHaveBeenCalledTimes(1);
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
    expect(button).toHaveTextContent("Loading Google…");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(mocks.signInWithGoogle).not.toHaveBeenCalled();

    await act(async () => {
      script.resolve();
    });
    await waitFor(() => expect(mocks.signInWithGoogle).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(mocks.loginWithIdToken).toHaveBeenCalledWith("id-token"));
    expect(mocks.prepareGoogleSignIn).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("on a fast tap asks for one more tap when the activation has lapsed, without an error", async () => {
    setUserActivation(false);
    const script = deferred();
    mocks.prepareGoogleSignIn.mockReturnValue(script.promise);
    const button = renderButton();

    fireEvent.click(button);
    expect(button).toHaveTextContent("Loading Google…");

    await act(async () => {
      script.resolve();
    });

    expect(mocks.signInWithGoogle).not.toHaveBeenCalled();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(/tap the button again/i);
    expect(button).toBeEnabled();
    expect(button).toHaveTextContent("Continue with Google");

    // The second tap is a fresh gesture and opens the popup synchronously.
    fireEvent.click(button);
    expect(mocks.signInWithGoogle).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(mocks.loginWithIdToken).toHaveBeenCalled());
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("asks for one more tap when the browser cannot report user activation", async () => {
    delete navigator.userActivation;
    const button = renderButton();

    fireEvent.click(button);
    await waitFor(() => expect(screen.getByRole("status")).toBeInTheDocument());
    expect(mocks.signInWithGoogle).not.toHaveBeenCalled();
  });

  it("reports a load failure with a message, then retries on the next click", async () => {
    mocks.prepareGoogleSignIn
      .mockImplementationOnce(() => Promise.reject({ code: "auth/network-request-failed" }))
      .mockImplementation(() => Promise.resolve());
    const button = renderButton();

    fireEvent.click(button);
    expect(await screen.findByRole("alert")).toHaveTextContent("auth/network-request-failed");
    expect(button).toBeEnabled();
    expect(mocks.signInWithGoogle).not.toHaveBeenCalled();

    fireEvent.click(button);
    expect(mocks.prepareGoogleSignIn).toHaveBeenCalledTimes(2);
    await waitFor(() => expect(mocks.signInWithGoogle).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(screen.queryByRole("alert")).not.toBeInTheDocument());
  });
});
