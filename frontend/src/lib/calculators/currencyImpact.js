// What a change in the value of a foreign currency does to a return counted in
// crowns. The visitor types two percentages and an amount, never quoted rates:
//   r = return of the investment in its own (foreign) currency, in %;
//   k = change of the foreign currency's value against the crown, in % (positive:
//       the crown weakened, the foreign currency is worth more crowns; negative:
//       the crown strengthened).
// Return in crowns: (1 + r) * (1 + k) - 1. The two effects multiply, so the
// result is not simply r + k.
// The currency of the investment is not named: no rate or price is used.

export const CURRENCY_LIMITS = Object.freeze({
  minReturnPct: -100,
  maxReturnPct: 1000,
  minRateChangePct: -99,
  maxRateChangePct: 1000,
  maxAmount: 1_000_000_000,
});

const fail = (error) => ({ ok: false, error });
const inRange = (value, min, max) => Number.isFinite(value) && value >= min && value <= max;

function validate({ returnPct, rateChangePct, amount }) {
  if (!inRange(returnPct, CURRENCY_LIMITS.minReturnPct, CURRENCY_LIMITS.maxReturnPct)) return "return";
  if (!inRange(rateChangePct, CURRENCY_LIMITS.minRateChangePct, CURRENCY_LIMITS.maxRateChangePct)) return "rate";
  if (!inRange(amount, 0.01, CURRENCY_LIMITS.maxAmount)) return "amount";
  return null;
}

/**
 * @param {{ returnPct: number, rateChangePct: number, amount: number }} input
 * @returns {{ ok: true, totalReturnPct: number, finalValue: number, gain: number }
 *          | { ok: false, error: "return"|"rate"|"amount" }}
 */
export function currencyImpact({ returnPct, rateChangePct, amount }) {
  const error = validate({ returnPct, rateChangePct, amount });
  if (error) return fail(error);
  const r = returnPct / 100;
  const k = rateChangePct / 100;
  const finalValue = amount * (1 + r) * (1 + k);
  return {
    ok: true,
    totalReturnPct: ((1 + r) * (1 + k) - 1) * 100,
    finalValue,
    gain: finalValue - amount,
  };
}
