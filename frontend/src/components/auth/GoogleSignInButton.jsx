import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuth } from "../../auth/AuthProvider";
import { getIdToken, mapFirebaseAuthError, prepareGoogleSignIn, signInWithGoogle } from "../../auth/firebase";
import { useAnalytics } from "../../analytics/AnalyticsProvider";
import { ANALYTICS_EVENTS } from "../../analytics/eventContract";
import { TRACKER_HOME } from "../../lib/routes";
import { postLoginTarget } from "../../lib/postLoginRedirect";
import { useT } from "../../i18n/I18nProvider";

// Google's multicolor "G" mark, unaltered, as its branding guidelines require.
function GoogleMark() {
  return (
    <svg aria-hidden="true" width="18" height="18" viewBox="0 0 48 48">
      <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
      <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
      <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
    </svg>
  );
}

/**
 * "Continue with Google" for both /login and /register. A first Google
 * sign-in creates the Portfyl account (the backend reports that as
 * `account_created`), so this one button is also a signup path and records
 * signup_completed itself. Google has already verified the address, so there
 * is no /verify-email step.
 *
 * Privacy: nothing here contacts Google (script, Firebase SDK, auth helper)
 * until the visitor clicks this button. Loading Google's script hands Google
 * the visitor's IP address and browser data, so hovering, focusing or pressing
 * the button does not start it (DirectCase finding, 2026-12-19); only the
 * click does.
 *
 * Popups: a browser only opens a popup while the click's user activation is
 * live, and a popup requested after an async gap is blocked. So the first
 * click loads Google and the button shows "Loading Google…". Once ready, the
 * popup is opened by itself only when the browser says the click's activation
 * is still live (`navigator.userActivation.isActive`, so it cannot be
 * blocked). Otherwise the button asks for one more click, which is then a
 * fresh, synchronous user gesture and opens the popup straight away. We never
 * show an error for this and never gamble on a popup that might be blocked.
 */
export default function GoogleSignInButton({ sourceSurface = "direct", disabled = false, termsAccepted = false }) {
  const t = useT();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { loginWithIdToken } = useAuth();
  const { capture } = useAnalytics();
  // idle | loading (Google not ready yet) | connecting (popup / sign-in) | tap-again
  const [phase, setPhase] = useState("idle");
  const [error, setError] = useState(null);
  const prepareRef = useRef(null);
  const readyRef = useRef(false);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  // Idempotent: one load per mount. A failure clears the cached promise so the
  // next click retries; the click that hit it reports it with a message.
  function prepare() {
    if (!prepareRef.current) {
      prepareRef.current = prepareGoogleSignIn().then(
        () => {
          readyRef.current = true;
        },
        (err) => {
          prepareRef.current = null;
          throw err;
        },
      );
    }
    return prepareRef.current;
  }

  async function signIn() {
    setPhase("connecting");
    try {
      const firebaseUser = await signInWithGoogle();
      if (!firebaseUser) return; // popup dismissed
      const idToken = await getIdToken(firebaseUser);
      // On /register the box is ticked before this button is enabled; the
      // server records the acceptance with the new account.
      const payload = await (termsAccepted
        ? loginWithIdToken(idToken, { termsAccepted: true })
        : loginWithIdToken(idToken));
      if (payload?.account_created) {
        capture(ANALYTICS_EVENTS.SIGNUP_COMPLETED, { source_surface: sourceSurface, auth_method: "google" });
      }
      navigate(postLoginTarget(searchParams, TRACKER_HOME), { replace: true });
    } catch (err) {
      if (err?.response?.data?.code === "terms_acceptance_required" && !termsAccepted) {
        // A first Google sign-in from /login: there is no box here, so send
        // the person to the register page, where the box is.
        navigate("/register", { state: { termsRequired: true } });
        return;
      }
      if (mountedRef.current) setError(t(mapFirebaseAuthError(err)));
    } finally {
      if (mountedRef.current) setPhase("idle");
    }
  }

  async function handleClick() {
    setError(null);
    if (!readyRef.current) {
      // Only now does anything contact Google.
      setPhase("loading");
      try {
        await prepare();
      } catch (err) {
        if (mountedRef.current) {
          setError(t(mapFirebaseAuthError(err)));
          setPhase("idle");
        }
        return;
      }
      if (!mountedRef.current) return;
      if (navigator.userActivation?.isActive !== true) {
        // The tap's activation has lapsed (or the browser cannot tell us), so
        // a popup now might be blocked: ask for one more tap instead.
        setPhase("tap-again");
        return;
      }
    }
    await signIn();
  }

  const busy = phase === "loading" || phase === "connecting";

  return (
    <div className="space-y-2">
      <button
        type="button"
        onClick={handleClick}
        disabled={busy || disabled}
        aria-busy={busy}
        className="btn-ghost w-full min-h-11 flex items-center justify-center gap-2.5 bg-surface text-ink font-medium disabled:opacity-60"
      >
        {busy ? <Loader2 size={18} className="animate-spin" aria-hidden="true" /> : <GoogleMark />}
        {phase === "loading"
          ? t("Loading Google…")
          : phase === "connecting"
            ? t("Connecting to Google…")
            : t("Continue with Google")}
      </button>
      {phase === "tap-again" && (
        <p role="status" className="text-xs text-muted">
          {t("Google is ready. Tap the button again to continue.")}
        </p>
      )}
      {error && (
        <p role="alert" className="text-xs text-loss">
          {error}
        </p>
      )}
    </div>
  );
}
