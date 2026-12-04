import { usePortfolio } from "../App";
import { useT } from "../i18n/I18nProvider";

// Shown instead of a page that works with one portfolio at a time (Import,
// the Stock position section, broker settings...) while "All portfolios" is
// active. It never lets such a page silently use the default portfolio: the
// user picks one, and the page renders as usual. Renders nothing otherwise.
//
// `title` (optional, already translated) names the section the notice stands
// in for, e.g. "Your position". `flat` swaps the raised card for the flat
// tinted panel (`rounded-xl bg-surface p-4`) used by the neighbouring panels
// on the Stock overview. Every call site gets the same width: at most
// `max-w-3xl`, left-aligned, and it sizes to its content (`self-start`), so it
// never stretches to the height of a sibling grid cell.
export default function CombinedViewNotice({ title, flat = false }) {
  const t = useT();
  const { isCombined, activePortfolios = [], setCurrentId } = usePortfolio();
  if (!isCombined) return null;

  const surface = flat ? "rounded-xl bg-surface p-4" : "card";

  return (
    <section
      className={`${surface} w-full max-w-3xl space-y-3 self-start`}
      role="status"
      aria-labelledby={title ? "combined-notice-heading" : undefined}
    >
      {title ? <h3 id="combined-notice-heading" className="section-title">{title}</h3> : null}
      <p className="text-sm text-ink">{t("This page works with one portfolio.")}</p>
      <div className="flex flex-wrap gap-2">
        {activePortfolios.map((p) => (
          <button key={p.id} type="button" className="btn-ghost" onClick={() => setCurrentId(p.id)}>
            {p.name}
          </button>
        ))}
      </div>
    </section>
  );
}
