import { CATEGORICAL } from "../lib/chartTheme";

// The dot colour for a portfolio. The colour the user picked wins; a portfolio
// without one gets a stable pick from the chart series tokens (DESIGN.md), keyed
// on its id, so it keeps the same colour on every page and across reloads while
// different portfolios usually differ. Eight series colours means two portfolios
// can still share one; that is acceptable for a marker next to the name.
export function portfolioColor(portfolio) {
  if (!portfolio) return undefined;
  if (portfolio.color) return portfolio.color;
  const key = String(portfolio.id ?? portfolio.public_id ?? portfolio.name ?? "");
  if (!key) return undefined;
  // FNV-1a: tiny, deterministic and well spread over short strings.
  let hash = 0x811c9dc5;
  for (let i = 0; i < key.length; i += 1) {
    hash ^= key.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return CATEGORICAL[hash % CATEGORICAL.length];
}
