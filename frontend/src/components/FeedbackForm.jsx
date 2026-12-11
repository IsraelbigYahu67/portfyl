import { useId, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { CheckCircle2, LoaderCircle, Send } from "lucide-react";

import { sendFeedback } from "../api";
import { useT, msg } from "../i18n/I18nProvider";
import { useCapacityMaxHeight } from "../lib/textareaCapacity";
import { FieldError } from "./auth/FormField";
import Select from "./ui/Select";

// Mirrors backend/models.py FEEDBACK_MESSAGE_MAX_LENGTH / FEEDBACK_PAGE_PATH_MAX_LENGTH.
export const FEEDBACK_MESSAGE_MAX_LENGTH = 2000;
const PAGE_PATH_MAX_LENGTH = 200;

const CATEGORIES = Object.freeze([
  { value: "bug", label: msg("Bug") },
  { value: "idea", label: msg("Idea") },
  { value: "question", label: msg("Question") },
  { value: "other", label: msg("Other") },
]);

// Write-only: the message goes to the operator and is never shown back, so it
// is only ever put in a textarea value (plain text), never rendered as markup.
export default function FeedbackForm() {
  const t = useT();
  const { pathname } = useLocation();
  const ids = useId();
  const messageId = `${ids}-message`;
  const noteId = `${ids}-note`;
  const [category, setCategory] = useState("idea");
  const [message, setMessage] = useState("");
  const [state, setState] = useState({ phase: "idle", error: "" });
  // The box can be dragged taller only up to what 2000 characters need (+10 %).
  const messageRef = useRef(null);
  useCapacityMaxHeight(messageRef, FEEDBACK_MESSAGE_MAX_LENGTH);

  const sending = state.phase === "sending";
  const trimmed = message.trim();

  function onChange(event) {
    setMessage(event.target.value);
    if (state.phase !== "sending") setState({ phase: "idle", error: "" });
  }

  async function submit(event) {
    event.preventDefault();
    if (sending || !trimmed) return;
    setState({ phase: "sending", error: "" });
    try {
      await sendFeedback({
        category,
        message: trimmed,
        ...(pathname.startsWith("/") && pathname.length <= PAGE_PATH_MAX_LENGTH ? { page_path: pathname } : {}),
      });
      setMessage("");
      setState({ phase: "sent", error: "" });
    } catch (error) {
      const status = error?.response?.status;
      let text = t("We couldn't send your feedback. Please try again.");
      if (status === 429) text = t("You have sent several messages recently. Please try again later.");
      else if (status === 422) text = t("Please check your message and try again.");
      setState({ phase: "error", error: text });
    }
  }

  return (
    <section aria-labelledby="help-feedback" className="card space-y-3">
      <h2 id="help-feedback" className="text-base font-semibold">{t("Send feedback")}</h2>
      <p className="text-sm text-muted">{t("Found a bug or have an idea? Tell us here. We read every message, but we may not reply to each one.")}</p>

      <form onSubmit={submit} className="space-y-3" noValidate>
        <div className="space-y-1.5">
          <span className="eyebrow">{t("Category")}</span>
          <Select
            aria-label={t("Category")}
            value={category}
            onChange={setCategory}
            disabled={sending}
            options={CATEGORIES.map(({ value, label }) => ({ value, label: t(label) }))}
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor={messageId} className="eyebrow">{t("Your message")}</label>
          <textarea
            id={messageId}
            ref={messageRef}
            value={message}
            onChange={onChange}
            maxLength={FEEDBACK_MESSAGE_MAX_LENGTH}
            rows={5}
            disabled={sending}
            aria-describedby={noteId}
            className="input min-h-[8rem] w-full resize-y"
          />
          <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-1">
            <p id={noteId} className="text-xs text-muted">{t("Do not include personal or financial account details.")}</p>
            <p className="financial-meta text-xs tabular-nums text-muted">
              {t("{count} / {max}", { count: message.length, max: FEEDBACK_MESSAGE_MAX_LENGTH })}
            </p>
          </div>
        </div>

        <button
          type="submit"
          disabled={sending || !trimmed}
          className="btn-primary inline-flex min-h-[44px] items-center gap-2 text-sm disabled:opacity-60 md:min-h-0"
        >
          {sending ? <LoaderCircle size={14} className="animate-spin" aria-hidden="true" /> : <Send size={14} aria-hidden="true" />}
          {sending ? t("Sending...") : t("Send feedback")}
        </button>

        {state.phase === "sent" && (
          <p role="status" className="flex items-center gap-2 text-sm text-gain">
            <CheckCircle2 size={16} aria-hidden="true" />
            {t("Thank you! Your feedback was sent.")}
          </p>
        )}
        <FieldError>{state.phase === "error" ? state.error : ""}</FieldError>
      </form>
    </section>
  );
}
