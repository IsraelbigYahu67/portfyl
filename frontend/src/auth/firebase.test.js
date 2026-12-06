import { beforeEach, expect, it, vi } from "vitest";

const sdk = vi.hoisted(() => ({
  appLoads: 0,
  authLoads: 0,
  getApps: vi.fn(),
  getApp: vi.fn(),
  initializeApp: vi.fn(),
  getAuth: vi.fn(),
  inMemoryPersistence: { kind: "memory" },
  setPersistence: vi.fn(),
  createUserWithEmailAndPassword: vi.fn(),
  signInWithEmailAndPassword: vi.fn(),
  sendEmailVerification: vi.fn(),
  sendPasswordResetEmail: vi.fn(),
  signOut: vi.fn(),
  updatePassword: vi.fn(),
  verifyBeforeUpdateEmail: vi.fn(),
  deleteUser: vi.fn(),
  signInWithCredential: vi.fn(),
  GoogleAuthProvider: { credential: vi.fn() },
  auth: { currentUser: null },
}));

// Stand-in for Google Identity Services (window.google.accounts.oauth2).
// `respond` decides what the popup does once requestAccessToken is called.
const google = {
  configs: [],
  requests: 0,
  respond: null,
};

function installGoogleIdentity() {
  window.google = {
    accounts: {
      oauth2: {
        initTokenClient: (config) => {
          google.configs.push(config);
          return {
            requestAccessToken: () => {
              google.requests += 1;
              google.respond(config);
            },
          };
        },
      },
    },
  };
}

vi.mock("firebase/app", () => {
  sdk.appLoads += 1;
  return {
    getApps: sdk.getApps,
    getApp: sdk.getApp,
    initializeApp: sdk.initializeApp,
  };
});
vi.mock("firebase/auth", () => {
  sdk.authLoads += 1;
  return {
    getAuth: sdk.getAuth,
    inMemoryPersistence: sdk.inMemoryPersistence,
    setPersistence: sdk.setPersistence,
    createUserWithEmailAndPassword: sdk.createUserWithEmailAndPassword,
    signInWithEmailAndPassword: sdk.signInWithEmailAndPassword,
    sendEmailVerification: sdk.sendEmailVerification,
    sendPasswordResetEmail: sdk.sendPasswordResetEmail,
    signOut: sdk.signOut,
    updatePassword: sdk.updatePassword,
    verifyBeforeUpdateEmail: sdk.verifyBeforeUpdateEmail,
    deleteUser: sdk.deleteUser,
    signInWithCredential: sdk.signInWithCredential,
    GoogleAuthProvider: sdk.GoogleAuthProvider,
  };
});

beforeEach(() => {
  vi.resetModules();
  sdk.appLoads = 0;
  sdk.authLoads = 0;
  sdk.auth.currentUser = null;
  sdk.getApps.mockReset().mockReturnValue([]);
  sdk.getApp.mockReset();
  sdk.initializeApp.mockReset().mockReturnValue({ name: "portfyl" });
  sdk.getAuth.mockReset().mockReturnValue(sdk.auth);
  sdk.setPersistence.mockReset().mockResolvedValue(undefined);
  sdk.createUserWithEmailAndPassword.mockReset();
  sdk.signInWithEmailAndPassword.mockReset().mockResolvedValue({ user: { uid: "user" } });
  sdk.sendEmailVerification.mockReset();
  sdk.sendPasswordResetEmail.mockReset();
  sdk.signOut.mockReset().mockResolvedValue(undefined);
  sdk.updatePassword.mockReset().mockResolvedValue(undefined);
  sdk.verifyBeforeUpdateEmail.mockReset().mockResolvedValue(undefined);
  sdk.deleteUser.mockReset().mockResolvedValue(undefined);
  sdk.GoogleAuthProvider.credential.mockReset().mockImplementation((idToken, accessToken) => ({ idToken, accessToken }));
  sdk.signInWithCredential.mockReset().mockResolvedValue({
    user: { uid: "google-user", getIdToken: vi.fn().mockResolvedValue("fresh-google-token") },
  });
  google.configs = [];
  google.requests = 0;
  google.respond = (config) => config.callback({ access_token: "google-access-token" });
  installGoogleIdentity();
  document.head.querySelectorAll("script").forEach((script) => script.remove());
  vi.unstubAllEnvs();
  vi.stubEnv("VITE_GOOGLE_OAUTH_CLIENT_ID", "client-id.apps.googleusercontent.com");
});

function firebaseError(code) {
  return Object.assign(new Error(code), { code });
}

it("does not load the SDK at adapter import and safely signs out before initialization", async () => {
  const firebase = await import("./firebase");

  expect(sdk.appLoads).toBe(0);
  expect(sdk.authLoads).toBe(0);
  await firebase.signOutFirebaseClient();
  expect(sdk.signOut).not.toHaveBeenCalled();
});

it("deletes a just-created Firebase user through the SDK", async () => {
  const firebase = await import("./firebase");
  const user = { uid: "just-created" };

  await firebase.deleteFirebaseUser(user);

  expect(sdk.deleteUser).toHaveBeenCalledWith(user);
  sdk.deleteUser.mockRejectedValueOnce(firebaseError("auth/requires-recent-login"));
  await expect(firebase.deleteFirebaseUser(user)).rejects.toMatchObject({ code: "auth/requires-recent-login" });
});

it("shares one initialized adapter and waits for memory persistence for concurrent sign-ins", async () => {
  let releasePersistence;
  sdk.setPersistence.mockImplementation(() => new Promise(resolve => { releasePersistence = resolve; }));
  const firebase = await import("./firebase");

  const first = firebase.signInWithEmailPassword("first@example.com", "secret");
  const second = firebase.signInWithEmailPassword("second@example.com", "secret");
  await vi.waitFor(() => expect(sdk.setPersistence).toHaveBeenCalledTimes(1));
  expect(sdk.initializeApp).toHaveBeenCalledTimes(1);
  expect(sdk.getAuth).toHaveBeenCalledTimes(1);
  expect(sdk.setPersistence).toHaveBeenCalledWith(sdk.auth, sdk.inMemoryPersistence);
  expect(sdk.signInWithEmailAndPassword).not.toHaveBeenCalled();

  releasePersistence();
  await Promise.all([first, second]);
  expect(sdk.signInWithEmailAndPassword).toHaveBeenCalledTimes(2);
});

it("retries an initialization setup failure on the next credential operation", async () => {
  sdk.setPersistence.mockRejectedValueOnce(new Error("persistence unavailable"));
  const firebase = await import("./firebase");

  await expect(firebase.signInWithEmailPassword("person@example.com", "secret")).rejects.toThrow("persistence unavailable");
  await expect(firebase.signInWithEmailPassword("person@example.com", "secret")).resolves.toEqual({ uid: "user" });
  expect(sdk.setPersistence).toHaveBeenCalledTimes(2);
  expect(sdk.signInWithEmailAndPassword).toHaveBeenCalledTimes(1);
});

it("cleans up a temporary Firebase user when reauthentication fails", async () => {
  sdk.auth.currentUser = { uid: "temporary" };
  sdk.signInWithEmailAndPassword.mockRejectedValueOnce(new Error("wrong password"));
  const firebase = await import("./firebase");

  await expect(firebase.reauthenticateWithPassword("person@example.com", "wrong")).rejects.toThrow("wrong password");
  expect(sdk.signOut).toHaveBeenCalledWith(sdk.auth);
});

it("enables Google sign-in only for an explicit build-time opt-in with a client ID", async () => {
  const firebase = await import("./firebase");

  vi.stubEnv("VITE_FIREBASE_GOOGLE_SIGN_IN", "");
  expect(firebase.isGoogleSignInEnabled()).toBe(false);
  vi.stubEnv("VITE_FIREBASE_GOOGLE_SIGN_IN", "1");
  expect(firebase.isGoogleSignInEnabled()).toBe(false);
  vi.stubEnv("VITE_FIREBASE_GOOGLE_SIGN_IN", "true");
  expect(firebase.isGoogleSignInEnabled()).toBe(true);
  vi.stubEnv("VITE_GOOGLE_OAUTH_CLIENT_ID", " ");
  expect(firebase.isGoogleSignInEnabled()).toBe(false);
});

it("signs in through Google's own popup and always offers the account chooser", async () => {
  const firebase = await import("./firebase");

  const user = await firebase.signInWithGoogle();

  expect(user).toEqual(expect.objectContaining({ uid: "google-user" }));
  expect(sdk.setPersistence).toHaveBeenCalledWith(sdk.auth, sdk.inMemoryPersistence);
  expect(google.configs[0]).toEqual(
    expect.objectContaining({
      client_id: "client-id.apps.googleusercontent.com",
      scope: "openid email profile",
      prompt: "select_account",
    }),
  );
  expect(google.configs[0]).not.toHaveProperty("login_hint");
  expect(sdk.GoogleAuthProvider.credential).toHaveBeenCalledWith(null, "google-access-token");
  expect(sdk.signInWithCredential).toHaveBeenCalledWith(sdk.auth, {
    idToken: null,
    accessToken: "google-access-token",
  });
});

it("does not touch Google when the adapter is imported or e-mail sign-in is used", async () => {
  delete window.google;
  const firebase = await import("./firebase");

  expect(document.head.querySelector("script")).toBeNull();

  await firebase.signInWithEmailPassword("person@example.com", "s3cret!123");

  // Only the Firebase e-mail/password path ran: no Google script, no popup.
  expect(document.head.querySelector("script")).toBeNull();
  expect(window.google).toBeUndefined();
  expect(google.requests).toBe(0);
});

it("injects Google's script only when Google sign-in is prepared", async () => {
  delete window.google;
  const firebase = await import("./firebase");
  expect(document.head.querySelector('script[src="https://accounts.google.com/gsi/client"]')).toBeNull();

  const preparing = firebase.prepareGoogleSignIn();
  const script = await vi.waitFor(() => {
    const found = document.head.querySelector('script[src="https://accounts.google.com/gsi/client"]');
    expect(found).not.toBeNull();
    return found;
  });
  installGoogleIdentity();
  script.onload();
  await preparing;
});

it("opens the popup without awaiting anything once Google sign-in is prepared", async () => {
  const firebase = await import("./firebase");
  await firebase.prepareGoogleSignIn();

  // Called synchronously inside the click handler: the popup must already be
  // requested before the first await so the browser's user activation holds.
  const pending = firebase.signInWithGoogle();
  expect(google.requests).toBe(1);
  await pending;
});

it("loads Google's script once when it is not on the page yet", async () => {
  delete window.google;
  const firebase = await import("./firebase");

  const first = firebase.prepareGoogleSignIn();
  const second = firebase.prepareGoogleSignIn();
  const scripts = await vi.waitFor(() => {
    const found = document.head.querySelectorAll('script[src="https://accounts.google.com/gsi/client"]');
    expect(found).toHaveLength(1);
    return found;
  });
  installGoogleIdentity();
  scripts[0].onload();

  await Promise.all([first, second]);
  await expect(firebase.signInWithGoogle()).resolves.toEqual(expect.objectContaining({ uid: "google-user" }));
});

it("reports a network error when Google's script cannot load, and retries next time", async () => {
  delete window.google;
  const firebase = await import("./firebase");

  const failed = firebase.prepareGoogleSignIn();
  const script = await vi.waitFor(() => {
    const found = document.head.querySelector("script");
    expect(found).not.toBeNull();
    return found;
  });
  script.onerror();
  await expect(failed).rejects.toMatchObject({ code: "auth/network-request-failed" });

  installGoogleIdentity();
  await expect(firebase.prepareGoogleSignIn()).resolves.toBeUndefined();
});

it.each([
  ["a closed popup", (config) => config.error_callback({ type: "popup_closed" })],
  ["a declined consent", (config) => config.callback({ error: "access_denied" })],
])("treats %s as a dismissal, not an error", async (_label, respond) => {
  google.respond = respond;
  const firebase = await import("./firebase");

  await expect(firebase.signInWithGoogle()).resolves.toBeNull();
  expect(sdk.signInWithCredential).not.toHaveBeenCalled();
});

it("reports a blocked popup", async () => {
  google.respond = (config) => config.error_callback({ type: "popup_failed_to_open" });
  const firebase = await import("./firebase");

  await expect(firebase.signInWithGoogle()).rejects.toMatchObject({ code: "auth/popup-blocked" });
});

it("propagates Firebase failures after the popup", async () => {
  sdk.signInWithCredential.mockRejectedValueOnce(firebaseError("auth/account-exists-with-different-credential"));
  const firebase = await import("./firebase");

  await expect(firebase.signInWithGoogle()).rejects.toMatchObject({
    code: "auth/account-exists-with-different-credential",
  });
});

it("reauthenticates with Google for the expected account and signs the temporary session out", async () => {
  sdk.signInWithCredential.mockImplementationOnce(async () => {
    sdk.auth.currentUser = { uid: "google-user" };
    return { user: { getIdToken: vi.fn().mockResolvedValue("fresh-google-token") } };
  });
  const firebase = await import("./firebase");

  await expect(firebase.reauthenticateWithGoogle("person@gmail.com")).resolves.toBe("fresh-google-token");
  expect(google.configs[0]).toEqual(
    expect.objectContaining({ prompt: "select_account", login_hint: "person@gmail.com" }),
  );
  expect(sdk.signOut).toHaveBeenCalledWith(sdk.auth);
});

it("returns null and still cleans up when Google reauthentication is dismissed", async () => {
  sdk.auth.currentUser = { uid: "temporary" };
  google.respond = (config) => config.error_callback({ type: "popup_closed" });
  const firebase = await import("./firebase");

  await expect(firebase.reauthenticateWithGoogle("person@gmail.com")).resolves.toBeNull();
  expect(sdk.signOut).toHaveBeenCalledWith(sdk.auth);
});

it("signs the temporary session out when Google reauthentication fails", async () => {
  sdk.auth.currentUser = { uid: "temporary" };
  sdk.signInWithCredential.mockRejectedValueOnce(firebaseError("auth/network-request-failed"));
  const firebase = await import("./firebase");

  await expect(firebase.reauthenticateWithGoogle("person@gmail.com")).rejects.toMatchObject({
    code: "auth/network-request-failed",
  });
  expect(sdk.signOut).toHaveBeenCalledWith(sdk.auth);
});

it.each([
  [{ code: "auth/popup-blocked" }, /blocked the Google sign-in window/],
  [{ code: "auth/account-exists-with-different-credential" }, /already has a Portfyl password/],
  [{ code: "auth/unauthorized-domain" }, /Google sign-in is not available/],
  [{ code: "auth/operation-not-allowed" }, /Google sign-in is not available/],
  [{ response: { data: { code: "identity_conflict" } } }, /different sign-in method/],
  [{ response: { data: { code: "beta_access_required" } } }, /private beta invitation/],
  [{ response: { data: { code: "email_verification_required" } } }, /not verified yet/],
  [{ response: { data: { code: "bot_check_failed" } } }, /sign-up check did not pass/],
  [{ response: { data: { code: "bot_check_required" } } }, /sign-up check did not pass/],
  [{ code: "auth/something-new" }, /Something went wrong/],
])("maps %o to actionable copy", async (error, message) => {
  const { mapFirebaseAuthError } = await import("./firebase");

  expect(mapFirebaseAuthError(error)).toMatch(message);
});

it("changes the password after proving the current one, and returns a fresh token", async () => {
  const user = { uid: "u", getIdToken: vi.fn().mockResolvedValue("fresh-token") };
  sdk.signInWithEmailAndPassword.mockResolvedValueOnce({ user });
  sdk.auth.currentUser = user;
  const firebase = await import("./firebase");

  const token = await firebase.changePasswordWithReauth("person@example.com", "old-secret", "new-secret-1");

  expect(sdk.signInWithEmailAndPassword).toHaveBeenCalledWith(sdk.auth, "person@example.com", "old-secret");
  expect(sdk.updatePassword).toHaveBeenCalledWith(user, "new-secret-1");
  expect(user.getIdToken).toHaveBeenCalledWith(true);
  expect(token).toBe("fresh-token");
  // The temporary Firebase session never outlives the call.
  expect(sdk.signOut).toHaveBeenCalledWith(sdk.auth);
});

it("never sets a new password when the current one is wrong", async () => {
  sdk.signInWithEmailAndPassword.mockRejectedValueOnce(firebaseError("auth/invalid-credential"));
  const firebase = await import("./firebase");

  await expect(firebase.changePasswordWithReauth("person@example.com", "wrong", "new-secret-1"))
    .rejects.toMatchObject({ code: "auth/invalid-credential" });
  expect(sdk.updatePassword).not.toHaveBeenCalled();
});

it("signs the temporary session out even when the SDK refuses the new password", async () => {
  const user = { uid: "u", getIdToken: vi.fn() };
  sdk.signInWithEmailAndPassword.mockResolvedValueOnce({ user });
  sdk.auth.currentUser = user;
  sdk.updatePassword.mockRejectedValueOnce(firebaseError("auth/weak-password"));
  const firebase = await import("./firebase");

  await expect(firebase.changePasswordWithReauth("person@example.com", "old-secret", "123"))
    .rejects.toMatchObject({ code: "auth/weak-password" });
  expect(sdk.signOut).toHaveBeenCalledWith(sdk.auth);
});

it("asks Firebase to verify the new e-mail address before it replaces the old one", async () => {
  const user = { uid: "u" };
  sdk.signInWithEmailAndPassword.mockResolvedValueOnce({ user });
  sdk.auth.currentUser = user;
  const firebase = await import("./firebase");

  await firebase.requestEmailChange("old@example.com", "secret-1", "new@example.com");

  expect(sdk.signInWithEmailAndPassword).toHaveBeenCalledWith(sdk.auth, "old@example.com", "secret-1");
  expect(sdk.verifyBeforeUpdateEmail).toHaveBeenCalledWith(
    user,
    "new@example.com",
    { url: `${window.location.origin}/login` },
  );
  expect(sdk.signOut).toHaveBeenCalledWith(sdk.auth);
});

it("does not ask for an e-mail change when the password is wrong", async () => {
  sdk.signInWithEmailAndPassword.mockRejectedValueOnce(firebaseError("auth/wrong-password"));
  const firebase = await import("./firebase");

  await expect(firebase.requestEmailChange("old@example.com", "bad", "new@example.com"))
    .rejects.toMatchObject({ code: "auth/wrong-password" });
  expect(sdk.verifyBeforeUpdateEmail).not.toHaveBeenCalled();
});
