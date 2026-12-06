// Labelled form fields for the sign-in pages and the account forms, with the
// error shown at the field it belongs to (audit 149): the input gets
// aria-invalid and aria-describedby pointing at the message, so a screen
// reader announces the problem on the field itself, and the "show password"
// toggle (audit 155) lives here once instead of in every form.
import { useId, useState } from "react";
import { Eye, EyeOff } from "lucide-react";

import { useT } from "../../i18n/I18nProvider";

export function FieldError({ id, children }) {
  if (!children) return null;
  return (
    <p id={id} role="alert" className="text-xs text-loss">
      {children}
    </p>
  );
}

// Props for the input of a field whose message has the id `errorId`.
export function invalidProps(errorId, hasError) {
  return hasError ? { "aria-invalid": true, "aria-describedby": errorId } : {};
}

// `error` is the message for this field (rendered under it). `invalid` +
// `describedBy` mark the field as part of a form-level error that is shown
// elsewhere (a wrong e-mail/password pair is about both fields).
function fieldState({ error, invalid, describedBy }, errorId) {
  if (error) return invalidProps(errorId, true);
  return invalid ? invalidProps(describedBy, true) : {};
}

// A text-like input (e-mail, name). `error` is the message for this field only.
export function FormField({ id, label, error, invalid, describedBy, className = "", ...inputProps }) {
  const generated = useId();
  const inputId = id ?? generated;
  const errorId = `${inputId}-error`;
  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="eyebrow">{label}</label>
      <input
        id={inputId}
        className={`input ${className}`}
        {...fieldState({ error, invalid, describedBy }, errorId)}
        {...inputProps}
      />
      <FieldError id={errorId}>{error}</FieldError>
    </div>
  );
}

// A password input with a "show password" button. The text is hidden again as
// soon as the field is left out of the page (no state survives a remount).
export function PasswordField({ id, label, error, invalid, describedBy, className = "", ...inputProps }) {
  const t = useT();
  const generated = useId();
  const inputId = id ?? generated;
  const errorId = `${inputId}-error`;
  const [visible, setVisible] = useState(false);
  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="eyebrow">{label}</label>
      <div className="relative">
        <input
          id={inputId}
          type={visible ? "text" : "password"}
          className={`input pr-11 ${className}`}
          // Keep the browser from capitalising or "correcting" a visible password.
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          {...fieldState({ error, invalid, describedBy }, errorId)}
          {...inputProps}
        />
        <button
          type="button"
          onClick={() => setVisible((value) => !value)}
          aria-label={visible ? t("Hide password") : t("Show password")}
          aria-pressed={visible}
          className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-r-[var(--radius-card)] text-muted hover:text-ink focus-visible:text-ink"
        >
          {visible ? <EyeOff size={16} aria-hidden="true" /> : <Eye size={16} aria-hidden="true" />}
        </button>
      </div>
      <FieldError id={errorId}>{error}</FieldError>
    </div>
  );
}
