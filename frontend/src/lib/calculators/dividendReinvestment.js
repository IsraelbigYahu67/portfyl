// Dividend reinvestment, in one currency (the calculator shows crowns). Two
// paths start from the same holding and the same assumptions and are compared:
//   - dividends reinvested: each dividend buys more of the same holding;
//   - dividends not reinvested: each dividend is paid out and kept as cash
//     (no interest on it).
//
// Model (the page explains it in words), per share, the price at the start is 1:
//   - the price grows by the yearly price growth g_p: P_t = (1 + g_p)^t;
//   - the dividend of year 1 is the dividend yield y of the starting price,
//     and it grows by the dividend growth g_d: D_t = y * (1 + g_d)^(t - 1);
//   - the dividend is paid at the END of the year on the shares held during it;
//   - reinvested, it buys shares at the end-of-year price: s_t = s_(t-1) + s_(t-1) * D_t / P_t;
//   - not reinvested, the number of shares stays the same.
// Value of the holding = shares * P_t. The "total" of the path that is not
// reinvested is the value of the holding plus the dividends received.
// Fees and any other costs are not part of it.

export const DIVIDEND_LIMITS = Object.freeze({
  maxYears: 60,
  maxYieldPct: 50,
  minGrowthPct: -50,
  maxGrowthPct: 50,
  maxAmount: 1_000_000_000,
});

const fail = (error) => ({ ok: false, error });
const inRange = (value, min, max) => Number.isFinite(value) && value >= min && value <= max;

/**
 * @param {{ initial: number, yieldPct: number, dividendGrowthPct: number, priceGrowthPct: number,
 *           years: number, reinvest: boolean }} input
 * @returns {{ ok: true, rows: Array<{ year: number, reinvestedValue: number, reinvestedDividends: number,
 *                                       plainValue: number, plainDividends: number }>,
 *             points: Array<{ year: number, reinvestedValue: number, plainTotal: number }>,
 *             reinvested: { value: number, dividends: number }, plain: { value: number, dividends: number, total: number },
 *             chosen: { value: number, dividends: number, total: number }, extraFromReinvesting: number }
 *          | { ok: false, error: "initial"|"yield"|"dividend_growth"|"price_growth"|"years"|"reinvest" }}
 * `rows` runs from year 1 to `years`; `points` starts with year 0 and holds what
 * the chart draws. `chosen` is the path picked by `reinvest`; `extraFromReinvesting` is
 * the reinvested value minus the total of the path that is not reinvested.
 */
export function dividendReinvestment({ initial, yieldPct, dividendGrowthPct, priceGrowthPct, years, reinvest }) {
  if (!inRange(initial, 0.01, DIVIDEND_LIMITS.maxAmount)) return fail("initial");
  if (!inRange(yieldPct, 0, DIVIDEND_LIMITS.maxYieldPct)) return fail("yield");
  if (!inRange(dividendGrowthPct, DIVIDEND_LIMITS.minGrowthPct, DIVIDEND_LIMITS.maxGrowthPct)) return fail("dividend_growth");
  if (!inRange(priceGrowthPct, DIVIDEND_LIMITS.minGrowthPct, DIVIDEND_LIMITS.maxGrowthPct)) return fail("price_growth");
  if (!Number.isInteger(years) || years < 1 || years > DIVIDEND_LIMITS.maxYears) return fail("years");
  if (typeof reinvest !== "boolean") return fail("reinvest");

  const yieldRate = yieldPct / 100;
  const dividendGrowth = 1 + dividendGrowthPct / 100;
  const priceGrowth = 1 + priceGrowthPct / 100;

  // Shares are counted so that the starting holding is `initial` at price 1.
  const plainShares = initial;
  let shares = initial;
  let reinvestedDividends = 0;
  let plainDividends = 0;
  const rows = [];
  const points = [{ year: 0, reinvestedValue: initial, plainTotal: initial }];
  for (let year = 1; year <= years; year += 1) {
    const price = priceGrowth ** year;
    const dividendPerShare = yieldRate * dividendGrowth ** (year - 1);
    const reinvestedCash = shares * dividendPerShare;
    reinvestedDividends += reinvestedCash;
    shares += reinvestedCash / price;
    plainDividends += plainShares * dividendPerShare;
    const row = {
      year,
      reinvestedValue: shares * price,
      reinvestedDividends,
      plainValue: plainShares * price,
      plainDividends,
    };
    rows.push(row);
    points.push({ year, reinvestedValue: row.reinvestedValue, plainTotal: row.plainValue + row.plainDividends });
  }

  const last = rows[rows.length - 1];
  const reinvested = { value: last.reinvestedValue, dividends: last.reinvestedDividends };
  const plain = { value: last.plainValue, dividends: last.plainDividends, total: last.plainValue + last.plainDividends };
  const chosen = reinvest
    ? { value: reinvested.value, dividends: reinvested.dividends, total: reinvested.value }
    : { value: plain.value, dividends: plain.dividends, total: plain.total };
  return { ok: true, rows, points, reinvested, plain, chosen, extraFromReinvesting: reinvested.value - plain.total };
}
