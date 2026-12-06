// Text alternatives for charts (audit 166). A chart is a picture; a screen
// reader user, or anyone who cannot make out a thin line, gets the same facts
// from one sentence: what is plotted, over which period, where it starts and
// ends and how far it ranges. Components put the sentence in the chart's
// aria-label (role="img") or, where a text list already sits beside the chart,
// hide the picture instead.

const isNumber = (value) => typeof value === "number" && Number.isFinite(value);

// Ends, lowest and highest of the numeric points of one series, or null when
// no point has a number. Points are in date order.
export function summarizeSeries(points, valueKey, dateKey = "date") {
  const real = (points ?? []).filter((point) => isNumber(point?.[valueKey]));
  if (!real.length) return null;
  const values = real.map((point) => point[valueKey]);
  return {
    firstDate: real[0][dateKey],
    lastDate: real[real.length - 1][dateKey],
    start: values[0],
    end: values[values.length - 1],
    min: Math.min(...values),
    max: Math.max(...values),
  };
}

// `t` translates; `subject` is already translated ("Portfolio value").
export function describeSeries({ t, subject, points, valueKey, dateKey = "date", formatValue, formatDate }) {
  const summary = summarizeSeries(points, valueKey, dateKey);
  if (!summary) return "";
  return t("{subject} from {from} to {to}: {start} at the start, {end} at the end, lowest {min}, highest {max}.", {
    subject,
    from: formatDate(summary.firstDate),
    to: formatDate(summary.lastDate),
    start: formatValue(summary.start),
    end: formatValue(summary.end),
    min: formatValue(summary.min),
    max: formatValue(summary.max),
  });
}

// "AAPL 50%, MSFT 30%, and 2 more": the largest slices of a pie or bar chart.
export function describeShares({ t, rows, limit = 5, formatShare }) {
  const sorted = [...rows].sort((a, b) => b.weight - a.weight);
  const shown = sorted.slice(0, limit).map((row) => `${row.name} ${formatShare(row.weight)}`);
  const hidden = sorted.length - limit;
  return hidden > 0 ? [...shown, t("and {count} more", { count: hidden })].join(", ") : shown.join(", ");
}
