import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchTradeNote, upsertTradeNote, deleteTradeNote } from "../api";
import { AlertTriangle, X, Loader2, TrendingUp, TrendingDown, Minus, Trash2 } from "lucide-react";
import { msg, useT } from "../i18n/I18nProvider";

const SENTIMENTS = [
  { value: "bullish", label: msg("Bullish"), icon: TrendingUp, color: "text-gain bg-gain/10 border-gain/30" },
  { value: "neutral", label: msg("Neutral"), icon: Minus, color: "text-muted bg-surface-hover border-hairline" },
  { value: "bearish", label: msg("Bearish"), icon: TrendingDown, color: "text-loss bg-loss/10 border-loss/30" },
];

// `portfolioId` is set from the combined view, where the note must name the
// portfolio of its transaction explicitly.
export default function TradeNoteModal({ transaction, onClose, portfolioId }) {
  const t = useT();
  const queryClient = useQueryClient();
  const [content, setContent] = useState("");
  const [tags, setTags] = useState("");
  const [sentiment, setSentiment] = useState(null);
  // The `updated_at` of the note as this editor last saw it. Sent with a save
  // so the server can refuse overwriting a newer version (audit 152).
  const [version, setVersion] = useState(null);
  // Set when a save was refused because the note changed elsewhere: the newest
  // version the server holds ({ current: note | null }).
  const [conflict, setConflict] = useState(null);

  const { data: note, isLoading } = useQuery({
    queryKey: ["trade-note", transaction.id],
    queryFn: () => fetchTradeNote(transaction.id, portfolioId),
  });

  useEffect(() => {
    if (note) {
      setContent(note.content || "");
      setTags(note.tags || "");
      setSentiment(note.sentiment || null);
      setVersion(note.updated_at || null);
    }
  }, [note]);

  const saveMut = useMutation({
    // `expected` is the version this save is checked against (null: a note
    // that does not exist yet, or an overwrite of a note deleted elsewhere).
    mutationFn: (expected) => upsertTradeNote(
      transaction.id,
      { content, tags: tags || null, sentiment, ...(expected ? { expected_updated_at: expected } : {}) },
      portfolioId,
    ),
    onMutate: () => setConflict(null),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["trade-note", transaction.id] });
      queryClient.invalidateQueries({ queryKey: ["trade-notes-all"] });
      onClose();
    },
    onError: (error) => {
      const detail = error?.response?.data?.detail;
      if (error?.response?.status === 409 && detail?.code === "edit_conflict") {
        setConflict({ current: detail.current ?? null });
      }
    },
  });

  const loadLatest = () => {
    const current = conflict?.current;
    setContent(current?.content || "");
    setTags(current?.tags || "");
    setSentiment(current?.sentiment || null);
    setVersion(current?.updated_at || null);
    setConflict(null);
    queryClient.invalidateQueries({ queryKey: ["trade-note", transaction.id] });
    queryClient.invalidateQueries({ queryKey: ["trade-notes-all"] });
  };

  const deleteMut = useMutation({
    mutationFn: () => deleteTradeNote(transaction.id, portfolioId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["trade-note", transaction.id] });
      queryClient.invalidateQueries({ queryKey: ["trade-notes-all"] });
      onClose();
    },
  });

  return (
    <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div className="card w-full max-w-lg space-y-4" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-bold text-lg">{t("Trade Note")}</h2>
            <p className="text-xs text-muted mt-0.5">
              {transaction.type.toUpperCase()} {transaction.shares} {transaction.ticker} @ ${transaction.price.toFixed(2)} &middot; {transaction.date}
            </p>
          </div>
          <button onClick={onClose} className="text-muted hover:text-ink" aria-label={t("Close")}><X size={18} /></button>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 size={20} className="animate-spin text-muted" />
          </div>
        ) : (
          <div className="space-y-4">
            <div>
              <label className="text-xs text-muted mb-1.5 block">{t("Your notes")}</label>
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder={t("Why did you make this trade? What was your thesis?")}
                aria-label={t("Your notes")}
                rows={4}
                className="w-full bg-surface border border-surface-border rounded-lg px-4 py-2.5 text-sm text-ink placeholder-muted focus:outline-none focus:border-brand resize-none"
              />
            </div>

            <div>
              <label className="text-xs text-muted mb-1.5 block">{t("Sentiment")}</label>
              <div className="flex gap-2">
                {SENTIMENTS.map(({ value, label, icon: Icon, color }) => (
                  <button
                    key={value}
                    onClick={() => setSentiment(sentiment === value ? null : value)}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-medium transition-all ${
                      sentiment === value ? color : "text-muted bg-surface-card border-hairline hover:border-brand"
                    }`}
                  >
                    <Icon size={13} />
                    {t(label)}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-xs text-muted mb-1.5 block">{t("Tags (comma-separated)")}</label>
              <input
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder={t("dip-buy, earnings, swing")}
                aria-label={t("Tags (comma-separated)")}
                className="w-full bg-surface border border-surface-border rounded-lg px-4 py-2.5 text-sm text-ink placeholder-muted focus:outline-none focus:border-brand"
              />
            </div>

            {conflict && (
              <div role="alert" className="space-y-2 rounded-lg border border-loss/30 bg-loss/10 px-4 py-3 text-sm text-loss">
                <p className="flex items-start gap-2">
                  <AlertTriangle size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
                  {conflict.current
                    ? t("This note was changed on another device or tab since you opened it. Nothing was saved.")
                    : t("This note was deleted on another device or tab since you opened it. Nothing was saved.")}
                </p>
                <div className="flex flex-wrap gap-2">
                  <button type="button" onClick={loadLatest} className="btn-ghost text-sm font-semibold min-h-11 md:min-h-0">
                    {conflict.current ? t("Load latest version") : t("Start from an empty note")}
                  </button>
                  <button
                    type="button"
                    onClick={() => saveMut.mutate(conflict.current?.updated_at ?? null)}
                    disabled={saveMut.isPending}
                    className="btn-ghost text-sm font-semibold min-h-11 md:min-h-0 disabled:opacity-40"
                  >
                    {t("Overwrite with mine")}
                  </button>
                </div>
              </div>
            )}

            <div className="flex gap-2 pt-1">
              {note?.content && (
                <button
                  onClick={() => window.confirm(t("Delete this note?")) && deleteMut.mutate()}
                  disabled={deleteMut.isPending}
                  className="flex items-center gap-1.5 text-loss hover:opacity-80 text-sm px-3 py-2"
                >
                  <Trash2 size={14} />
                  {t("Delete")}
                </button>
              )}
              <div className="flex-1" />
              <button onClick={onClose} className="btn-ghost px-4">{t("Cancel")}</button>
              <button
                onClick={() => saveMut.mutate(version)}
                disabled={saveMut.isPending || !content.trim()}
                className="btn-primary px-5"
              >
                {saveMut.isPending ? t("Saving…") : t("Save Note")}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
