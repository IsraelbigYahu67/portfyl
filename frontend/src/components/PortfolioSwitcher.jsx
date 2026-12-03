import { useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Briefcase, Check, ChevronDown, Layers, Pencil, Plus, Trash2, X } from "lucide-react";
import { usePortfolio } from "../App";
import { COMBINED_PORTFOLIO_ID, createPortfolio, deletePortfolio, updatePortfolio } from "../api";
import { useFocusTrap } from "../hooks/useFocusTrap";
import { useT } from "../i18n/I18nProvider";
import BrokerIcon, { primaryBroker } from "./BrokerIcon";
import { useConfirm } from "./ui/ConfirmDialog";
import { useToast } from "./ui/Toast";

// Rendered in a portal: the switcher sits inside the sidebar, whose
// backdrop-filter/z-index stacking context would otherwise keep this
// `position: fixed` overlay underneath the page's cards.
function NameModal({ title, initial = "", confirmLabel, busy, onCancel, onSubmit }) {
  const t = useT();
  const [name, setName] = useState(initial);
  const inputRef = useRef(null);
  const titleId = useId();
  const panelRef = useFocusTrap({ active: true, onEscape: onCancel, initialFocusRef: inputRef });

  useEffect(() => {
    inputRef.current?.select();
  }, []);

  const submit = (e) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    onSubmit(trimmed);
  };

  return createPortal(
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center bg-black/30 p-4"
      style={{ backdropFilter: "blur(var(--blur-overlay))" }}
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onCancel();
      }}
    >
      <form
        ref={panelRef}
        onSubmit={submit}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="card w-full max-w-sm space-y-4"
      >
        <div className="flex items-center justify-between">
          <h2 id={titleId} className="font-bold text-lg">{title}</h2>
          <button type="button" onClick={onCancel} aria-label={t("Close")} className="text-muted hover:text-ink">
            <X size={18} />
          </button>
        </div>
        <input
          ref={inputRef}
          className="input"
          placeholder={t("Portfolio name")}
          aria-label={t("Portfolio name")}
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={64}
          required
        />
        <div className="flex gap-2 pt-1">
          <button type="button" onClick={onCancel} className="btn-ghost flex-1">
            {t("Cancel")}
          </button>
          <button type="submit" className="btn-primary flex-1" disabled={busy || !name.trim()}>
            {busy ? t("Saving…") : confirmLabel}
          </button>
        </div>
      </form>
    </div>,
    document.body,
  );
}

// `compact` is the phone top-bar variant: the root is not positioned, so the
// menu anchors to the (relative) header and spans its width instead of the
// narrow slot the button sits in; the button is a 44px-tall pill.
export default function PortfolioSwitcher({ compact = false }) {
  const t = useT();
  const { activePortfolios, portfolios: allPortfolios, current, isCombined = false, setCurrentId, refetchPortfolios } = usePortfolio();
  const portfolios = activePortfolios || allPortfolios || [];
  // The combined view needs something to combine: only with two or more active
  // portfolios (the provider also falls back from a stale stored "all").
  const canCombine = portfolios.length >= 2;
  const currentLabel = isCombined ? t("All portfolios") : current?.name;
  const queryClient = useQueryClient();
  const confirm = useConfirm();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState(null); // "create" | "rename"
  const [renameTarget, setRenameTarget] = useState(null);
  const containerRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const onClick = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, [open]);

  const createMut = useMutation({
    mutationFn: (name) => createPortfolio({ name }),
    onSuccess: (created, name) => {
      setMode(null);
      refetchPortfolios().then(() => {
        if (created?.id) setCurrentId(created.id);
      });
      toast.success(t("Portfolio “{name}” created", { name: created?.name || name }));
    },
  });

  const renameMut = useMutation({
    mutationFn: ({ id, name }) => updatePortfolio(id, { name }),
    onSuccess: (_data, { name }) => {
      setMode(null);
      setRenameTarget(null);
      queryClient.invalidateQueries({ queryKey: ["portfolios"] });
      toast.success(t("Renamed to “{name}”", { name }));
    },
  });

  const deleteMut = useMutation({
    mutationFn: (id) => deletePortfolio(id),
    onSuccess: (_data, deletedId) => {
      // If we deleted the active one, fall back to whatever's left.
      if (deletedId === current?.id) {
        const remaining = portfolios.filter((p) => p.id !== deletedId);
        const next = remaining.find((p) => p.is_default) || remaining[0];
        if (next) setCurrentId(next.id);
      }
      refetchPortfolios();
      toast.success(t("Portfolio deleted"));
    },
  });

  const handleDelete = async (p) => {
    if (portfolios.length <= 1) return;
    const ok = await confirm({
      title: t("Delete “{name}”?", { name: p.name }),
      message: t("This permanently removes all its transactions ({count}) and any broker connection in it.", { count: p.transaction_count ?? 0 }),
      confirmLabel: t("Delete"),
      danger: true,
    });
    if (ok) deleteMut.mutate(p.id);
  };

  const onSelect = (id) => {
    if (id !== current?.id || isCombined) {
      setCurrentId(id);
    }
    setOpen(false);
  };

  const onSelectAll = () => {
    if (!isCombined) setCurrentId(COMBINED_PORTFOLIO_ID);
    setOpen(false);
  };

  // With the "All portfolios" row on top, the portfolio rows start one step
  // later in the stagger.
  const rowOffset = canCombine ? 1 : 0;

  return (
    <div ref={containerRef} className={compact ? "static" : "relative"}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={currentLabel
          ? t("Switch portfolio (current: {name})", { name: currentLabel })
          : t("Switch portfolio (none selected)")}
        className={`w-full flex items-center gap-2 bg-surface border border-surface-border rounded-lg px-3 py-2 text-left hover:border-brand transition-colors ${compact ? "min-h-11" : ""}`}
      >
        <Briefcase size={14} className="text-brand shrink-0" />
        <div className="flex-1 min-w-0">
          <div className="text-xs text-muted leading-none mb-0.5">{t("Portfolio")}</div>
          <div className="text-sm font-medium truncate">
            {currentLabel ?? "—"}
          </div>
        </div>
        <ChevronDown size={14} className={`text-muted transition-transform ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div
          className={`pf-menu absolute z-40 border border-surface-border rounded-lg shadow-lg py-1 max-h-80 overflow-y-auto ${compact ? "left-3 right-3 top-full mt-1" : "left-0 right-0 mt-1"}`}
          // Warm themes use a translucent card colour; lay it over the solid
          // page background so the sidebar nav does not show through the menu.
          style={{ background: "linear-gradient(var(--surface-card), var(--surface-card)), var(--bg)" }}
        >
          {canCombine && (
            <div
              style={{ "--i": 0 }}
              className={`pf-row relative flex items-center gap-2 px-2.5 py-1.5 text-sm hover:bg-surface-hover ${
                isCombined ? "text-brand" : "text-ink"
              }`}
            >
              <button
                onClick={onSelectAll}
                className="flex min-h-[44px] flex-1 items-center gap-2 min-w-0 text-left md:min-h-0"
              >
                <span className="w-3.5 shrink-0">
                  {isCombined && <Check size={14} />}
                </span>
                <span
                  aria-hidden="true"
                  style={{ width: 32, height: 32, background: "var(--brand-light)", color: "var(--brand)", boxShadow: "var(--clay-raise-sm, none)" }}
                  className="inline-grid shrink-0 place-items-center rounded-[10px]"
                >
                  <Layers size={16} />
                </span>
                <span className="min-w-0 flex-1 truncate font-medium">{t("All portfolios")}</span>
              </button>
            </div>
          )}
          {portfolios.map((p, index) => {
            const active = !isCombined && p.id === current?.id;
            return (
              <div
                key={p.id}
                style={{ "--i": index + rowOffset }}
                className={`pf-row relative flex items-center gap-2 px-2.5 py-1.5 text-sm group hover:bg-surface-hover ${
                  active ? "text-brand" : "text-ink"
                }`}
              >
                <button
                  onClick={() => onSelect(p.id)}
                  className="flex min-h-[44px] flex-1 items-center gap-2 min-w-0 text-left md:min-h-0"
                >
                  <span className="w-3.5 shrink-0">
                    {active && <Check size={14} />}
                  </span>
                  <BrokerIcon broker={primaryBroker(p)} />
                  <span className="min-w-0 flex-1 truncate font-medium">{p.name}</span>
                </button>
                <span className="flex shrink-0 items-center md:pointer-events-none md:absolute md:right-1.5 md:top-1/2 md:-translate-y-1/2 md:rounded-full md:bg-surface-card md:px-1 md:opacity-0 md:shadow-sm md:group-hover:pointer-events-auto md:group-hover:opacity-100 md:group-focus-within:pointer-events-auto md:group-focus-within:opacity-100">
                <button
                  title={t("Rename")}
                  aria-label={t("Rename {name}", { name: p.name })}
                  onClick={(e) => {
                    e.stopPropagation();
                    setRenameTarget(p);
                    setMode("rename");
                    setOpen(false);
                  }}
                  className="grid min-h-[44px] min-w-[44px] place-items-center text-muted hover:text-ink md:min-h-0 md:min-w-0 md:p-1.5"
                >
                  <Pencil size={12} />
                </button>
                <button
                  title={portfolios.length <= 1 ? t("Cannot delete the last portfolio") : t("Delete")}
                  aria-label={t("Delete {name}", { name: p.name })}
                  disabled={portfolios.length <= 1}
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDelete(p);
                  }}
                  className="grid min-h-[44px] min-w-[44px] place-items-center text-muted hover:text-loss disabled:opacity-20 disabled:cursor-not-allowed md:min-h-0 md:min-w-0 md:p-1.5"
                >
                  <Trash2 size={12} />
                </button>
                </span>
              </div>
            );
          })}

          <div className="border-t border-surface-border mt-1 pt-1">
            <button
              onClick={() => {
                setMode("create");
                setOpen(false);
              }}
              className="w-full flex items-center gap-2 px-2.5 py-1.5 text-sm text-muted hover:bg-surface-hover"
            >
              <Plus size={14} />
              {t("New portfolio")}
            </button>
          </div>
        </div>
      )}

      {mode === "create" && (
        <NameModal
          title={t("New portfolio")}
          confirmLabel={t("Create")}
          busy={createMut.isPending}
          onCancel={() => setMode(null)}
          onSubmit={(name) => createMut.mutate(name)}
        />
      )}

      {mode === "rename" && renameTarget && (
        <NameModal
          title={t("Rename “{name}”", { name: renameTarget.name })}
          initial={renameTarget.name}
          confirmLabel={t("Save")}
          busy={renameMut.isPending}
          onCancel={() => {
            setMode(null);
            setRenameTarget(null);
          }}
          onSubmit={(name) => renameMut.mutate({ id: renameTarget.id, name })}
        />
      )}

      {(createMut.isError || renameMut.isError || deleteMut.isError) && (
        <p className="text-xs text-loss mt-1 px-1">
          {createMut.error?.response?.data?.detail ||
            renameMut.error?.response?.data?.detail ||
            deleteMut.error?.response?.data?.detail ||
            t("Action failed")}
        </p>
      )}
    </div>
  );
}
