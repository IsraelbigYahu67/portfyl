// Which form field a Firebase error is about, so the message can be shown at
// that field (audit 149). Kept apart from firebase.js: that module is the
// lazily-loaded SDK adapter (and is mocked wholesale in page tests).
//
// "email" / "password" name a field; null means the error is about the whole
// attempt (a wrong e-mail/password pair, a network failure, too many tries)
// and belongs in the form-level message.
const FIELD_BY_CODE = {
  "auth/email-already-in-use": "email",
  "auth/invalid-email": "email",
  "auth/missing-email": "email",
  "auth/weak-password": "password",
  "auth/missing-password": "password",
};

export function authErrorField(error) {
  return FIELD_BY_CODE[error?.code] ?? null;
}
