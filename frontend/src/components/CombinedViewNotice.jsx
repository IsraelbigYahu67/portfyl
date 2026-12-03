import { usePortfolio } from "../App";
import { useT } from "../i18n/I18nProvider";

// Shown instead of a page that works with one portfolio at a time (Import,
// the Stock position section, broker settings...) while "All portfolios" is
// active. It never lets such a page silently use the default portfolio: the
// user picks one, and the page renders as usual. Renders nothing otherwise.
export default function CombinedViewNotice() {
  const t = useT();
  const { isCombined, activePortfolios = [], setCurrentId } = usePortfolio();
  if (!isCombined) return null;

  return (
    <section className="card space-y-3" role="status">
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
