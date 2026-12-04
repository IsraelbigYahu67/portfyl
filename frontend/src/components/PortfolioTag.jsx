// A portfolio's colour dot and name, used where the combined view mixes rows
// from several portfolios (Transactions, Cash). The dot is the colour the user
// picked for that portfolio (data, not a theme colour); without one it is a
// stable chart-series colour derived from the portfolio (see portfolioColor).
import { portfolioColor } from "./portfolioColor";

export default function PortfolioTag({ portfolio, className = "" }) {
  if (!portfolio) return null;
  return (
    <span className={`inline-flex min-w-0 items-center gap-1.5 ${className}`}>
      <span
        aria-hidden="true"
        className="h-2.5 w-2.5 shrink-0 rounded-full"
        style={{ backgroundColor: portfolioColor(portfolio) }}
      />
      <span className="truncate">{portfolio.name}</span>
    </span>
  );
}
