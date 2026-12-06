import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  configureRequestContext,
  exchangeSession,
  fetchMe,
  logoutAllSessions,
  logoutSession,
  setCsrfRefreshHandler,
} from "../api";
import { signOutFirebaseClient } from "./firebase";
import { useAnalytics } from "../analytics/AnalyticsProvider";
import BotCheckDialog from "./BotCheckDialog";
import ServerUnavailable from "../components/errors/ServerUnavailable";
import { clearConnectStep } from "../lib/onboardingConnect";
import { clearIntendedBroker } from "../lib/signupIntent";
import { clearReferralCode, readReferralCode } from "../lib/referral";

const AuthContext = createContext(null);

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth() must be used within an <AuthProvider>");
  }
  return ctx;
}

// Only a real "you are not signed in" answer may sign the person out. No
// answer at all (network error, offline), a server error (5xx, which includes
// Cloudflare's 502/503/504), a timeout (408) or rate limiting (429) means the
// server could not tell us, so the session must be left alone. Everything else
// (401 above all) is the server answering, and counts as signed out.
export function isServerUnreachable(error) {
  const status = error?.response?.status;
  if (!error?.response || typeof status !== "number") return true;
  return status >= 500 || status === 408 || status === 429;
}

function pickWorkspace(workspaces, preferredId) {
  if (!workspaces?.length) return null;
  if (preferredId) {
    const match = workspaces.find((w) => w.id === preferredId);
    if (match) return match;
  }
  return workspaces[0];
}

/**
 * Owns the Portfyl user/workspace/CSRF state: `/api/auth/me` bootstraps it on
 * mount, `loginWithIdToken` exchanges a verified Firebase ID token for it, and
 * `logout`/`logoutAll` tear it down. Firebase itself is only ever touched here
 * to sign the browser client out immediately after a successful exchange —
 * see docs/superpowers/specs/2026-09-01-portfyl-multiuser-foundation-design.md.
 */
export function AuthProvider({ children }) {
  const queryClient = useQueryClient();
  const analytics = useAnalytics();
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState(null);
  const [workspaces, setWorkspaces] = useState([]);
  const [currentWorkspaceId, setCurrentWorkspaceId] = useState(null);
  const [csrfToken, setCsrfToken] = useState(null);
  // Set when the startup account check could not reach the server (see
  // isServerUnreachable); the app is replaced by the "server unavailable" screen.
  const [startupError, setStartupError] = useState(false);
  const [retrying, setRetrying] = useState(false);

  const currentWorkspace = useMemo(
    () => pickWorkspace(workspaces, currentWorkspaceId),
    [workspaces, currentWorkspaceId]
  );

  // Every identity/workspace change invalidates every previously-fetched
  // resource — a stale holding, alert, or note from a different account must
  // never flash on screen (see design spec, "clears the React Query cache
  // whenever identity or workspace changes").
  const applyAccount = useCallback(
    (payload, preferredWorkspaceId) => {
      const nextWorkspaces = payload?.workspaces || [];
      const nextWorkspace = pickWorkspace(nextWorkspaces, preferredWorkspaceId);
      const nextCsrfToken = payload?.csrf_token || null;
      setUser(payload?.user || null);
      setWorkspaces(nextWorkspaces);
      setCurrentWorkspaceId(nextWorkspace?.id || null);
      setCsrfToken(nextCsrfToken);
      configureRequestContext({ workspaceId: nextWorkspace?.id || null, csrfToken: nextCsrfToken });
      queryClient.clear();
    },
    [queryClient]
  );

  const clearAccount = useCallback(() => {
    setUser(null);
    setWorkspaces([]);
    setCurrentWorkspaceId(null);
    setCsrfToken(null);
    configureRequestContext({ workspaceId: null, csrfToken: null });
    queryClient.clear();
  }, [queryClient]);

  // api.js replays a request that failed with 403 csrf_failed once the token
  // has been re-read. Only the token is refreshed: applyAccount would also
  // clear the query cache, which a CSRF refresh must not do.
  const workspaceIdRef = useRef(null);
  useEffect(() => {
    workspaceIdRef.current = currentWorkspace?.id ?? null;
  }, [currentWorkspace?.id]);

  useEffect(() => {
    setCsrfRefreshHandler(async () => {
      const payload = await fetchMe();
      const nextCsrfToken = payload?.csrf_token || null;
      setCsrfToken(nextCsrfToken);
      configureRequestContext({ workspaceId: workspaceIdRef.current, csrfToken: nextCsrfToken });
    });
    return () => setCsrfRefreshHandler(null);
  }, []);

  // The startup account check. Also the retry of the "server unavailable"
  // screen: the in-flight guard keeps the button, the timer and the browser's
  // `online` event from stacking requests.
  const mounted = useRef(true);
  const checking = useRef(false);
  const runStartupCheck = useCallback(() => {
    if (checking.current) return;
    checking.current = true;
    setRetrying(true);
    fetchMe()
      .then((payload) => {
        if (!mounted.current) return;
        applyAccount(payload, workspaceIdRef.current);
        setStartupError(false);
        setReady(true);
      })
      .catch((error) => {
        if (!mounted.current) return;
        if (isServerUnreachable(error)) {
          setStartupError(true);
          return;
        }
        clearAccount();
        setStartupError(false);
        setReady(true);
      })
      .finally(() => {
        checking.current = false;
        if (mounted.current) setRetrying(false);
      });
  }, [applyAccount, clearAccount]);

  useEffect(() => {
    mounted.current = true;
    runStartupCheck();
    return () => {
      mounted.current = false;
    };
    // Intentionally run once on mount only — runStartupCheck is stable, and
    // re-running this on every render would refetch the account each time.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Identifies the signed-in user with analytics once the account has fully
  // loaded (a user id AND a provisioned workspace) and consent is accepted,
  // in whichever order those become true first. currentWorkspace.id only
  // gates *when* this fires -- it is never sent as an identify property,
  // only the opaque user id is.
  useEffect(() => {
    if (analytics.ready && analytics.consent === "accepted" && user?.id && currentWorkspace?.id) {
      analytics.identify(String(user.id));
    }
  }, [analytics.ready, analytics.consent, analytics.identify, user?.id, currentWorkspace?.id]);

  // The new-account bot check. The server asks for it (`bot_check_required`)
  // only when an exchange would create a new account. One dialog serves every
  // caller waiting at that moment (VerifyEmail polls), via the shared promise.
  const botCheck = useRef(null);
  const [botCheckOpen, setBotCheckOpen] = useState(false);

  const askBotCheck = useCallback(() => {
    if (!botCheck.current) {
      let resolve;
      const promise = new Promise((done) => {
        resolve = done;
      });
      botCheck.current = { promise, resolve };
      setBotCheckOpen(true);
    }
    return botCheck.current.promise;
  }, []);

  // `token` is the Turnstile token, or null when the person cancelled.
  const finishBotCheck = useCallback((token) => {
    const pending = botCheck.current;
    botCheck.current = null;
    setBotCheckOpen(false);
    pending?.resolve(token);
  }, []);

  const cancelBotCheck = useCallback(() => finishBotCheck(null), [finishBotCheck]);

  const loginWithIdToken = useCallback(
    async (idToken, { termsAccepted = false } = {}) => {
      // Sent only when the register page's box was ticked (first Google sign-in).
      const accepted = termsAccepted ? { termsAccepted: true } : null;
      // The code of the referral link this visitor arrived with, if any, held
      // in memory only (lib/referral.js; never stored on the device). The server
      // uses it only when this exchange creates the account.
      const referralCode = readReferralCode();
      const extra = { ...accepted, ...(referralCode ? { referralCode } : {}) };
      let payload;
      try {
        payload = await (Object.keys(extra).length ? exchangeSession(idToken, extra) : exchangeSession(idToken));
      } catch (error) {
        if (error?.response?.data?.code !== "bot_check_required") throw error;
        const turnstileToken = await askBotCheck();
        // Cancelled: the caller gets the original error. One retry only; a
        // `bot_check_failed` on it is the caller's to show.
        if (!turnstileToken) throw error;
        payload = await exchangeSession(idToken, { turnstileToken, ...extra });
      }
      // The exchange went through, so the code has done its job: forget it.
      clearReferralCode();
      applyAccount(payload);
      // The backend session cookie is now the durable credential; the
      // Firebase client session served its one purpose (proving the e-mail)
      // and must not linger in the browser.
      try {
        await signOutFirebaseClient();
      } catch {
        // Best-effort — a client-side sign-out failure must not undo an
        // already-established backend session.
      }
      return payload;
    },
    [applyAccount, askBotCheck]
  );

  // The local sign-out only happens once the server has really ended the
  // session. If the request fails (even after api.js's csrf_failed retry), the
  // session cookie is still valid, so wiping local state would only pretend:
  // a reload would silently sign the user back in. Leave them signed in and
  // let the caller show the error. A 401 means the session is already gone,
  // which is the outcome the user wanted.
  const finishSignOut = useCallback(
    (error) => {
      if (error && error?.response?.status !== 401) throw error;
      clearAccount();
      // An explicit sign-out, unlike an unauthenticated initial /me request,
      // ends this browser's analytics identity too.
      analytics.reset();
    },
    [clearAccount, analytics.reset]
  );

  const logout = useCallback(async () => {
    try {
      await logoutSession();
    } catch (error) {
      finishSignOut(error);
      return;
    }
    finishSignOut();
  }, [finishSignOut]);

  const logoutAll = useCallback(async () => {
    try {
      await logoutAllSessions();
    } catch (error) {
      finishSignOut(error);
      return;
    }
    finishSignOut();
  }, [finishSignOut]);

  // The server erased the signed-in account (its last workspace was deleted)
  // and already cleared the session cookie, so there is nothing to revoke:
  // just forget the local state, which sends the app back to the login screen.
  const accountDeleted = useCallback(() => {
    // The remembered broker choices belong to the erased account: a new
    // sign-up on this device must start onboarding at the broker step.
    clearConnectStep();
    clearIntendedBroker();
    clearAccount();
    analytics.reset();
  }, [clearAccount, analytics.reset]);

  // A workspace was deleted but the user keeps another one: re-read the
  // account so the deleted workspace disappears from the list and the next
  // one becomes current.
  const reloadAccount = useCallback(async () => {
    const payload = await fetchMe();
    applyAccount(payload);
    return payload;
  }, [applyAccount]);

  const selectWorkspace = useCallback(
    (workspaceId) => {
      const match = workspaces.find((w) => w.id === workspaceId);
      if (!match || match.id === currentWorkspaceId) return;
      setCurrentWorkspaceId(match.id);
      configureRequestContext({ workspaceId: match.id, csrfToken });
      queryClient.clear();
      // Same person, different workspace: drop any workspace-scoped adapter
      // state and re-identify by user id only -- the workspace itself is
      // never sent to analytics.
      analytics.reset();
      if (user?.id) analytics.identify(String(user.id));
    },
    [workspaces, currentWorkspaceId, csrfToken, queryClient, analytics.reset, analytics.identify, user?.id]
  );

  const value = useMemo(
    () => ({
      ready,
      user,
      workspaces,
      currentWorkspace,
      csrfToken,
      loginWithIdToken,
      logout,
      logoutAll,
      accountDeleted,
      reloadAccount,
      selectWorkspace,
    }),
    [ready, user, workspaces, currentWorkspace, csrfToken, loginWithIdToken, logout, logoutAll, accountDeleted, reloadAccount, selectWorkspace]
  );

  return (
    <AuthContext.Provider value={value}>
      {startupError ? <ServerUnavailable onRetry={runStartupCheck} retrying={retrying} /> : children}
      <BotCheckDialog open={botCheckOpen} onToken={finishBotCheck} onCancel={cancelBotCheck} />
    </AuthContext.Provider>
  );
}
