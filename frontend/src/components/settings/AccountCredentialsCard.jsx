import { useState } from "react";
import { AlertCircle, CheckCircle2, KeyRound, Loader2, Mail } from "lucide-react";

import { useAuth } from "../../auth/AuthProvider";
import { changePasswordWithReauth, mapFirebaseAuthError, requestEmailChange } from "../../auth/firebase";
import { authErrorField } from "../../auth/fieldErrors";
import { useI18n } from "../../i18n/I18nProvider";
import { FormField, PasswordField } from "../auth/FormField";

const MIN_PASSWORD_LENGTH = 8;

// Firebase answers a wrong password with one of these (which one depends on
// the project's enumeration-protection setting).
const WRONG_PASSWORD_CODES = new Set(["auth/invalid-credential", "auth/wrong-password", "auth/user-not-found"]);

// Turns a Firebase error from the "prove the current password" step into
// { message, field }. A wrong password belongs to the current-password field.
function credentialError(error, t) {
  if (WRONG_PASSWORD_CODES.has(error?.code)) {
    return { message: t("Your current password is incorrect."), field: "current" };
  }
  const field = authErrorField(error);
  return { message: t(mapFirebaseAuthError(error)), field };
}

function Notice({ children }) {
  return (
    <div role="status" aria-live="polite">
      {children && (
        <p className="flex items-center gap-2 rounded-lg border border-gain/30 bg-gain/10 px-4 py-3 text-sm text-gain">
          <CheckCircle2 size={16} className="shrink-0" aria-hidden="true" />{children}
        </p>
      )}
    </div>
  );
}

function SubmitButton({ pending, icon: Icon, children }) {
  return (
    <button
      type="submit"
      disabled={pending}
      className="btn-primary inline-flex items-center justify-center gap-2 text-sm min-h-11 md:min-h-0 disabled:opacity-40"
    >
      {pending ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <Icon size={16} aria-hidden="true" />}
      {children}
    </button>
  );
}

function ChangePasswordForm({ email }) {
  const { t } = useI18n();
  const { loginWithIdToken } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [submitting, setSubmitting] = useState(false);
  // { message, field }: field is "current", "next", "confirm" or null.
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const fieldError = (field) => (error?.field === field ? error.message : null);

  async function handleSubmit(event) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    if (!current) {
      setError({ message: t("Enter your current password."), field: "current" });
      return;
    }
    if (next.length < MIN_PASSWORD_LENGTH) {
      setError({ message: t("Choose a password with at least {min} characters.", { min: MIN_PASSWORD_LENGTH }), field: "next" });
      return;
    }
    if (next === current) {
      setError({ message: t("Choose a password that is different from the current one."), field: "next" });
      return;
    }
    if (next !== confirm) {
      setError({ message: t("Passwords don't match."), field: "confirm" });
      return;
    }
    setSubmitting(true);
    let idToken;
    try {
      idToken = await changePasswordWithReauth(email, current, next);
    } catch (err) {
      setError(credentialError(err, t));
      setSubmitting(false);
      return;
    }
    try {
      // The backend now sees the new password: it ends every other session and
      // gives this browser a fresh one.
      await loginWithIdToken(idToken);
      setCurrent("");
      setNext("");
      setConfirm("");
      setNotice(t("Password changed. Your other devices were signed out."));
    } catch {
      setError({
        message: t("Your password was changed, but this session could not be refreshed. Log in again with the new password."),
        field: null,
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate aria-labelledby="change-password-heading">
      <div>
        <h4 id="change-password-heading" className="text-sm font-semibold text-ink">{t("Change password")}</h4>
        <p className="mt-0.5 text-xs text-muted">{t("Other devices are signed out when you change it.")}</p>
      </div>
      {/* Lets password managers update the right saved login. */}
      <input type="email" autoComplete="username" value={email} readOnly hidden />
      <PasswordField
        id="change-password-current"
        label={t("Current password")}
        autoComplete="current-password"
        required
        value={current}
        onChange={(event) => setCurrent(event.target.value)}
        error={fieldError("current")}
      />
      <PasswordField
        id="change-password-new"
        label={t("New password")}
        autoComplete="new-password"
        required
        minLength={MIN_PASSWORD_LENGTH}
        value={next}
        onChange={(event) => setNext(event.target.value)}
        error={fieldError("next")}
      />
      <PasswordField
        id="change-password-confirm"
        label={t("Confirm new password")}
        autoComplete="new-password"
        required
        value={confirm}
        onChange={(event) => setConfirm(event.target.value)}
        error={fieldError("confirm")}
      />
      {error && !error.field && (
        <p role="alert" className="flex items-center gap-2 rounded-lg border border-loss/30 bg-loss/10 px-4 py-3 text-sm text-loss">
          <AlertCircle size={16} className="shrink-0" aria-hidden="true" />{error.message}
        </p>
      )}
      <Notice>{notice}</Notice>
      <SubmitButton pending={submitting} icon={KeyRound}>{t("Change password")}</SubmitButton>
    </form>
  );
}

function ChangeEmailForm({ email }) {
  const { t } = useI18n();
  const [newEmail, setNewEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  // { message, field }: field is "email", "current" or null.
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const fieldError = (field) => (error?.field === field ? error.message : null);

  async function handleSubmit(event) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    const address = newEmail.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)) {
      setError({ message: t("Enter a valid e-mail address."), field: "email" });
      return;
    }
    if (address.toLowerCase() === String(email).toLowerCase()) {
      setError({ message: t("That is already your sign-in e-mail."), field: "email" });
      return;
    }
    if (!password) {
      setError({ message: t("Enter your current password."), field: "current" });
      return;
    }
    setSubmitting(true);
    try {
      await requestEmailChange(email, password, address);
      setNewEmail("");
      setPassword("");
      setNotice(t("We sent a confirmation link to {email}. Your sign-in e-mail stays {current} until you open it.", { email: address, current: email }));
    } catch (err) {
      setError(credentialError(err, t));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate aria-labelledby="change-email-heading">
      <div>
        <h4 id="change-email-heading" className="text-sm font-semibold text-ink">{t("Change sign-in e-mail")}</h4>
        <p className="mt-0.5 text-xs text-muted">
          {t("We send a link to the new address. Your old address is told about the change and can undo it.")}
        </p>
      </div>
      <FormField
        id="change-email-new"
        label={t("New e-mail")}
        type="email"
        autoComplete="email"
        required
        value={newEmail}
        onChange={(event) => setNewEmail(event.target.value)}
        error={fieldError("email")}
      />
      <PasswordField
        id="change-email-password"
        label={t("Current password")}
        autoComplete="current-password"
        required
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        error={fieldError("current")}
      />
      {error && !error.field && (
        <p role="alert" className="flex items-center gap-2 rounded-lg border border-loss/30 bg-loss/10 px-4 py-3 text-sm text-loss">
          <AlertCircle size={16} className="shrink-0" aria-hidden="true" />{error.message}
        </p>
      )}
      <Notice>{notice}</Notice>
      <SubmitButton pending={submitting} icon={Mail}>{t("Send confirmation link")}</SubmitButton>
    </form>
  );
}

// Settings -> Security: the password and the sign-in e-mail (audit 153). Both
// forms re-authenticate with the current password in Firebase first.
export default function AccountCredentialsCard() {
  const { t } = useI18n();
  const { user } = useAuth();
  const email = user?.email ?? "";

  return (
    <div className="space-y-6 rounded-xl border border-surface-border bg-surface-card p-6">
      <div>
        <h3 className="text-lg font-semibold">{t("Sign-in details")}</h3>
        <p className="mt-0.5 text-sm text-muted">
          {email ? t("You sign in with {email}.", { email }) : t("Change your password or sign-in e-mail.")}
        </p>
        <p className="mt-1 text-xs text-muted">
          {t("Signed in with Google? Your password and e-mail are managed in your Google account, not here.")}
        </p>
      </div>
      <ChangePasswordForm email={email} />
      <div className="border-t border-surface-border pt-6">
        <ChangeEmailForm email={email} />
      </div>
    </div>
  );
}
