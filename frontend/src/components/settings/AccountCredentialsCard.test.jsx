import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import AccountCredentialsCard from "./AccountCredentialsCard";
import { I18nProvider } from "../../i18n/I18nProvider";
import { legacyColorClassesIn } from "../../test/legacyClasses";

const mocks = vi.hoisted(() => ({
  changePasswordWithReauth: vi.fn(),
  requestEmailChange: vi.fn(),
  loginWithIdToken: vi.fn(),
}));

vi.mock("../../auth/firebase", () => ({
  changePasswordWithReauth: mocks.changePasswordWithReauth,
  requestEmailChange: mocks.requestEmailChange,
  mapFirebaseAuthError: (error) => `mapped:${error?.code}`,
}));
vi.mock("../../auth/AuthProvider", () => ({
  useAuth: () => ({ user: { email: "me@example.com" }, loginWithIdToken: mocks.loginWithIdToken }),
}));

function mount() {
  return render(
    <I18nProvider initial="en">
      <AccountCredentialsCard />
    </I18nProvider>,
  );
}

const firebaseError = (code) => Object.assign(new Error(code), { code });

beforeEach(() => {
  vi.clearAllMocks();
  mocks.changePasswordWithReauth.mockResolvedValue("fresh-token");
  mocks.requestEmailChange.mockResolvedValue(undefined);
  mocks.loginWithIdToken.mockResolvedValue({});
});

function fillPassword({ current = "old-secret-1", next = "new-secret-12", confirm = next } = {}) {
  fireEvent.change(screen.getByLabelText("Current password", { selector: "#change-password-current" }), { target: { value: current } });
  fireEvent.change(screen.getByLabelText("New password"), { target: { value: next } });
  fireEvent.change(screen.getByLabelText("Confirm new password"), { target: { value: confirm } });
  fireEvent.click(screen.getByRole("button", { name: "Change password" }));
}

describe("change password", () => {
  it("proves the current password, sets the new one and refreshes this session", async () => {
    mount();
    fillPassword();

    await waitFor(() => expect(mocks.loginWithIdToken).toHaveBeenCalledWith("fresh-token"));
    expect(mocks.changePasswordWithReauth).toHaveBeenCalledWith("me@example.com", "old-secret-1", "new-secret-12");
    expect(await screen.findByText(/password changed/i)).toBeInTheDocument();
    // The fields are emptied after success.
    expect(screen.getByLabelText("New password")).toHaveValue("");
  });

  it("rejects a short new password at its field without calling Firebase", async () => {
    mount();
    fillPassword({ next: "short", confirm: "short" });

    expect(await screen.findByRole("alert")).toHaveTextContent(/at least 8 characters/i);
    expect(screen.getByLabelText("New password")).toHaveAttribute("aria-invalid", "true");
    expect(mocks.changePasswordWithReauth).not.toHaveBeenCalled();
  });

  it("rejects a confirmation that does not match", async () => {
    mount();
    fillPassword({ next: "new-secret-12", confirm: "other-secret-12" });

    expect(await screen.findByRole("alert")).toHaveTextContent(/don't match/i);
    expect(screen.getByLabelText("Confirm new password")).toHaveAttribute("aria-invalid", "true");
    expect(mocks.changePasswordWithReauth).not.toHaveBeenCalled();
  });

  it("rejects a new password equal to the current one", async () => {
    mount();
    fillPassword({ current: "same-secret-12", next: "same-secret-12" });

    expect(await screen.findByRole("alert")).toHaveTextContent(/different/i);
    expect(mocks.changePasswordWithReauth).not.toHaveBeenCalled();
  });

  it("says the current password is wrong at that field", async () => {
    mocks.changePasswordWithReauth.mockRejectedValueOnce(firebaseError("auth/invalid-credential"));
    mount();
    fillPassword();

    expect(await screen.findByRole("alert")).toHaveTextContent("Your current password is incorrect.");
    expect(screen.getByLabelText("Current password", { selector: "#change-password-current" })).toHaveAttribute("aria-invalid", "true");
    expect(mocks.loginWithIdToken).not.toHaveBeenCalled();
  });

  it("tells the person to log in again when the password changed but the session could not be refreshed", async () => {
    mocks.loginWithIdToken.mockRejectedValueOnce(new Error("offline"));
    mount();
    fillPassword();

    expect(await screen.findByRole("alert")).toHaveTextContent(/password was changed/i);
  });

  it("uses the mapped Firebase message for other failures", async () => {
    mocks.changePasswordWithReauth.mockRejectedValueOnce(firebaseError("auth/too-many-requests"));
    mount();
    fillPassword();

    expect(await screen.findByRole("alert")).toHaveTextContent("mapped:auth/too-many-requests");
  });
});

describe("change e-mail", () => {
  function fillEmail({ email = "new@example.com", password = "old-secret-1" } = {}) {
    fireEvent.change(screen.getByLabelText("New e-mail"), { target: { value: email } });
    fireEvent.change(screen.getByLabelText("Current password", { selector: "#change-email-password" }), { target: { value: password } });
    fireEvent.click(screen.getByRole("button", { name: "Send confirmation link" }));
  }

  it("asks for a confirmation link and explains that nothing changed yet", async () => {
    mount();
    fillEmail();

    await waitFor(() => expect(mocks.requestEmailChange).toHaveBeenCalledWith("me@example.com", "old-secret-1", "new@example.com"));
    const notice = await screen.findByText(/we sent a confirmation link/i);
    expect(notice).toHaveTextContent("new@example.com");
    expect(notice).toHaveTextContent(/until you open/i);
  });

  it("refuses the address the account already uses", async () => {
    mount();
    fillEmail({ email: "ME@example.com" });

    expect(await screen.findByRole("alert")).toHaveTextContent(/already your sign-in e-mail/i);
    expect(screen.getByLabelText("New e-mail")).toHaveAttribute("aria-invalid", "true");
    expect(mocks.requestEmailChange).not.toHaveBeenCalled();
  });

  it("refuses something that is not an e-mail address", async () => {
    mount();
    fillEmail({ email: "not-an-address" });

    expect(await screen.findByRole("alert")).toHaveTextContent(/valid e-mail/i);
    expect(mocks.requestEmailChange).not.toHaveBeenCalled();
  });

  it("says the password is wrong at the password field", async () => {
    mocks.requestEmailChange.mockRejectedValueOnce(firebaseError("auth/wrong-password"));
    mount();
    fillEmail();

    expect(await screen.findByRole("alert")).toHaveTextContent("Your current password is incorrect.");
    expect(screen.getByLabelText("Current password", { selector: "#change-email-password" })).toHaveAttribute("aria-invalid", "true");
  });
});

it("points Google accounts to Google", () => {
  mount();

  expect(screen.getByText(/signed in with google/i)).toBeInTheDocument();
});

it("uses theme tokens, not legacy colour classes", async () => {
  expect(await legacyColorClassesIn(new URL("./AccountCredentialsCard.jsx", import.meta.url))).toEqual([]);
});
