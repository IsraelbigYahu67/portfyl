import { useId, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { LogIn } from "lucide-react";
import { useAuth } from "../auth/AuthProvider";
import { TRACKER_HOME } from "../lib/routes";
import { postLoginTarget } from "../lib/postLoginRedirect";
import { authErrorField } from "../auth/fieldErrors";
import { FieldError, FormField, PasswordField } from "../components/auth/FormField";
import {
  getIdToken,
  isGoogleSignInEnabled,
  mapFirebaseAuthError,
  signInWithEmailPassword,
} from "../auth/firebase";
import { sendVerificationEmail } from "../auth/authEmail";
import AuthMethodDivider from "../components/auth/AuthMethodDivider";
import GoogleSignInButton from "../components/auth/GoogleSignInButton";
import { rich, useI18n } from "../i18n/I18nProvider";

// The legal documents exist in Czech and English only; other app languages get
// the English text and the link says so (same rule as Register.jsx). The two
// labels are the document titles, as in Settings' "Legal documents" list.
const LEGAL_LINKS = {
  cs: { terms: "Obchodní podmínky", privacy: "Zásady ochrany osobních údajů" },
  en: { terms: "Terms of Service", privacy: "Privacy Policy" },
};

export default function Login() {
  const { t, language } = useI18n();
  const legalLang = language === "cs" ? "cs" : "en";
  const legalSuffix = language === "cs" || language === "en" ? "" : ` ${t("(in English)")}`;
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { loginWithIdToken } = useAuth();
  const emailId = useId();
  const passwordId = useId();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  // { message, field }: field is "email", "password" or null (about the whole attempt).
  const [error, setError] = useState(null);
  const formErrorId = `${emailId}-form-error`;
  const [unverifiedUser, setUnverifiedUser] = useState(null);
  const [resendStatus, setResendStatus] = useState("idle"); // idle | sending | sent

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setUnverifiedUser(null);
    setResendStatus("idle");
    setSubmitting(true);
    // Kept outside the try body so the catch branch can still offer a resend
    // action using the just-signed-in Firebase user, if we got that far.
    let firebaseUser = null;
    try {
      firebaseUser = await signInWithEmailPassword(email, password);
      if (!firebaseUser.emailVerified) {
        setUnverifiedUser(firebaseUser);
        return;
      }
      const idToken = await getIdToken(firebaseUser, true);
      await loginWithIdToken(idToken);
      navigate(postLoginTarget(searchParams, TRACKER_HOME), { replace: true });
    } catch (err) {
      // The client SDK's emailVerified flag can be stale (cached ID token
      // claims); the backend is the source of truth and re-rejects with this
      // code if verification actually isn't complete yet.
      if (err?.response?.status === 403 && err?.response?.data?.code === "email_verification_required") {
        setUnverifiedUser(firebaseUser || { email });
      } else {
        setError({ message: t(mapFirebaseAuthError(err)), field: authErrorField(err) });
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    if (!unverifiedUser?.getIdToken && !unverifiedUser?.email) return;
    setResendStatus("sending");
    try {
      if (unverifiedUser.getIdToken) {
        await sendVerificationEmail(unverifiedUser);
      }
      setResendStatus("sent");
    } catch {
      setResendStatus("idle");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6 bg-bg">
      <div className="w-full max-w-sm space-y-6">
        <div className="flex flex-col items-center gap-2 text-center">
          <img src="/portfyl-mark.svg" alt="" className="w-12 h-12 object-contain" />
          <h1 className="font-display font-bold text-xl text-ink">{t("Log in to Portfyl")}</h1>
          <p className="text-sm text-muted">{t("Track your portfolio, dividends, and taxes in one place.")}</p>
        </div>

        {searchParams.get("verified") === "1" && (
          <p role="status" className="text-sm text-gain text-center">
            {t("E-mail verified. Log in to continue.")}
          </p>
        )}

        <form onSubmit={handleSubmit} className="card space-y-4" noValidate>
          <FormField
            id={emailId}
            label={t("E-mail")}
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={error?.field === "email" ? error.message : null}
            invalid={Boolean(error) && !error.field}
            describedBy={formErrorId}
          />
          <PasswordField
            id={passwordId}
            label={t("Password")}
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={error?.field === "password" ? error.message : null}
            invalid={Boolean(error) && !error.field}
            describedBy={formErrorId}
          />

          {unverifiedUser && (
            <div role="status" className="text-xs text-ink bg-surface-hover rounded-lg p-3 space-y-2">
              <p>
                {rich(
                  t("Please verify your e-mail before logging in — we sent a verification link to <b>{email}</b>. Check your inbox (and spam folder).", { email: unverifiedUser.email || email }),
                  { b: (words) => <span className="font-medium">{words}</span> },
                )}
              </p>
              {unverifiedUser.getIdToken && (
                <button
                  type="button"
                  onClick={handleResend}
                  disabled={resendStatus === "sending"}
                  className="text-brand font-medium hover:underline disabled:opacity-50"
                >
                  {resendStatus === "sent"
                    ? t("Verification e-mail sent")
                    : resendStatus === "sending"
                    ? t("Sending…")
                    : t("Resend verification e-mail")}
                </button>
              )}
            </div>
          )}

          {/* A wrong e-mail/password pair is about both fields, so it sits under them. */}
          <FieldError id={formErrorId}>{error && !error.field ? error.message : null}</FieldError>

          <button type="submit" className="btn-primary w-full flex items-center justify-center gap-2" disabled={submitting}>
            <LogIn size={15} />
            {submitting ? t("Logging in…") : t("Log in")}
          </button>

          <div className="flex items-center justify-between text-xs pt-1">
            <Link to="/forgot-password" className="text-muted hover:text-brand">
              {t("Forgot password?")}
            </Link>
            <Link to="/register" className="text-muted hover:text-brand">
              {t("Create an account")}
            </Link>
          </div>
        </form>

        {isGoogleSignInEnabled() && (
          <div className="space-y-4">
            <AuthMethodDivider />
            <GoogleSignInButton />
          </div>
        )}

        <p className="text-xs text-muted text-center space-x-3">
          <a href={`/terms?lang=${legalLang}`} target="_blank" rel="noreferrer" className="text-brand hover:underline">
            {LEGAL_LINKS[legalLang].terms}{legalSuffix}
          </a>
          <a href={`/privacy?lang=${legalLang}`} target="_blank" rel="noreferrer" className="text-brand hover:underline">
            {LEGAL_LINKS[legalLang].privacy}{legalSuffix}
          </a>
        </p>
      </div>
    </div>
  );
}
