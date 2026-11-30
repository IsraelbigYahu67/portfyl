// "My year in Portfyl": the pure half of the share card. Everything here turns
// numbers the dashboard already holds into a 1080x1350 SVG string; nothing
// touches the DOM, the network, cookies or storage (the picture is made in the
// browser and never uploaded; see cardImage.js for the PNG step).
//
// What may appear on the card: the year's return in %, a count of dividend
// payouts, tickers with their weights. Never a price or a quote (market-data
// rights are not cleared for public display, growth-channels plan section 2).
// Absolute amounts (portfolio value, dividends received) are an explicit
// opt-in: the caller passes `amounts` only when the user switched them on.
//
// Colors come from the Clay tokens in lib/themeTokens.js, not from CSS
// variables: an SVG turned into an image cannot see the page's stylesheet.

import { formatPercent } from "../../lib/format";
import { CLAY_TOKENS } from "../../lib/themeTokens";

// Cloud edition only (growth-channels plan, section 2): the local build never
// shows the button.
export const YEAR_CARD_ENABLED = import.meta.env.VITE_PORTFYL_EDITION === "cloud";
export const YEAR_CARD_SIZE = Object.freeze({ width: 1080, height: 1350 });
export const YEAR_CARD_DOMAIN = "portfyl.com";
// Max weight rows: five holdings plus the neutral "Other" remainder.
export const YEAR_CARD_MAX_HOLDINGS = 5;

// UTM convention of the growth-channels plan, section 5 (share card).
export function yearCardShareUrl(year) {
  return `https://portfyl.com/?utm_source=share&utm_medium=card&utm_campaign=year-${year}`;
}

const MIN_FONT = 32; // 1080px wide card seen at ~1/3 on a phone: 32px is ~11-12px
const DISPLAY_FONT = '"Plus Jakarta Sans Variable", "Plus Jakarta Sans", "Segoe UI", system-ui, -apple-system, Arial, sans-serif';
const BODY_FONT = '"Inter Variable", Inter, "Segoe UI", system-ui, -apple-system, Arial, sans-serif';
const MONO_FONT = '"JetBrains Mono Variable", "JetBrains Mono", ui-monospace, Consolas, monospace';

const finite = (value) => typeof value === "number" && Number.isFinite(value);

export function escapeXml(text) {
  return String(text).replace(/[<>&"']/g, (char) => (
    { "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;", "'": "&apos;" }[char]
  ));
}

// The year's payouts, counted from the dividend forecast the dashboard loads:
// one entry per company and month the ledger credited ("paid"). Null when the
// forecast is not available (a plan without dividend analysis), so the card
// leaves the row out instead of showing a made-up zero.
export function countDividendPayouts(forecast) {
  if (!Array.isArray(forecast?.months)) return null;
  return forecast.months.reduce(
    (sum, month) => sum + (month.entries ?? []).filter((entry) => entry.status === "paid").length,
    0,
  );
}

// The year's return: the last point of the year-to-date performance series
// (time-weighted, from the user's own ledger), as a percent. Null when the
// series is empty or has no usable number.
export function yearReturnPct(series) {
  if (!Array.isArray(series) || series.length === 0) return null;
  const last = series[series.length - 1]?.pnl_pct;
  return finite(last) ? last : null;
}

// Top weights as the card shows them: tickers and weights only, biggest first,
// with the remainder as one neutral "Other" row. Anything that is not a
// positive, finite weight is dropped.
export function buildWeightRows(holdings, { maxHoldings = YEAR_CARD_MAX_HOLDINGS } = {}) {
  const rows = (Array.isArray(holdings) ? holdings : [])
    .filter((holding) => holding?.ticker && finite(holding.weight) && holding.weight > 0)
    .map((holding) => ({ ticker: String(holding.ticker).toUpperCase(), weight: holding.weight }))
    .sort((a, b) => b.weight - a.weight);
  const shown = rows.slice(0, maxHoldings);
  const total = rows.reduce((sum, row) => sum + row.weight, 0);
  const shownTotal = shown.reduce((sum, row) => sum + row.weight, 0);
  // The remainder is only the holdings that did not make the list; a
  // remainder under half a point is rounding noise, not a position.
  const other = rows.length > shown.length ? total - shownTotal : 0;
  return { holdings: shown, other: other >= 0.5 ? other : null };
}

// Rough text width, enough to stop a long translation running off the card.
function fitText(text, size, maxWidth, { minSize = MIN_FONT, factor = 0.6 } = {}) {
  let fontSize = size;
  while (fontSize > minSize && text.length * fontSize * factor > maxWidth) fontSize -= 2;
  const textLength = text.length * fontSize * factor > maxWidth ? Math.round(maxWidth) : null;
  return { fontSize, textLength };
}

function text(content, { x, y, size, weight = 600, fill, anchor = "start", family = BODY_FONT, maxWidth }) {
  const value = String(content);
  const fit = maxWidth ? fitText(value, size, maxWidth) : { fontSize: size, textLength: null };
  const attrs = [
    `x="${x}"`,
    `y="${y}"`,
    `font-family='${family}'`,
    `font-size="${fit.fontSize}"`,
    `font-weight="${weight}"`,
    `fill="${fill}"`,
    anchor !== "start" ? `text-anchor="${anchor}"` : "",
    fit.textLength ? `textLength="${fit.textLength}" lengthAdjust="spacingAndGlyphs"` : "",
  ].filter(Boolean).join(" ");
  return `<text ${attrs}>${escapeXml(value)}</text>`;
}

// The Portfyl mark (public/portfyl-mark.svg) drawn from the palette tokens.
function logoMark(x, y, size) {
  const tokens = CLAY_TOKENS;
  const scale = size / 70;
  return [
    `<g transform="translate(${x} ${y}) scale(${scale})">`,
    `<clipPath id="mark-clip"><rect width="70" height="70" rx="20"/></clipPath>`,
    `<g clip-path="url(#mark-clip)">`,
    `<rect width="70" height="70" fill="${tokens.chart[4]}"/>`,
    `<path d="M0 0H70L0 70Z" fill="${tokens.brand}"/>`,
    `</g>`,
    `<rect x="18" y="14" width="10" height="44" rx="5" fill="${tokens.bg}"/>`,
    `<circle cx="36" cy="32" r="18" fill="${tokens.bg}"/>`,
    `<path d="M38 30V12A18 18 0 0 1 56 30Z" fill="${tokens.chart[2]}"/>`,
    `</g>`,
  ].join("");
}

/**
 * The card's content, validated and ready to draw.
 *
 * `returnPct` and `dividendCount` may be null (not available for this
 * workspace); the card then simply leaves the number out. `amounts` is null
 * unless the user opted in, and then holds already formatted strings
 * `{ value, dividends }` (either may be null).
 */
export function buildYearCardModel({ year, returnPct = null, dividendCount = null, holdings = [], amounts = null }) {
  const weights = buildWeightRows(holdings);
  const hasAmounts = Boolean(amounts && (amounts.value || amounts.dividends));
  return {
    year,
    returnPct: finite(returnPct) ? returnPct : null,
    dividendCount: Number.isInteger(dividendCount) && dividendCount > 0 ? dividendCount : null,
    weights,
    amounts: hasAmounts ? { value: amounts.value ?? null, dividends: amounts.dividends ?? null } : null,
  };
}

/**
 * The 1080x1350 SVG. `labels` are the already translated strings:
 * { title, returnLabel, payoutsLabel, weightsLabel, otherLabel, valueLabel,
 *   dividendsLabel, note }.
 */
export function buildYearCardSvg(model, labels) {
  const { width, height } = YEAR_CARD_SIZE;
  const tokens = CLAY_TOKENS;
  const left = 96;
  const right = width - 96;
  const inner = right - left;
  const parts = [];

  parts.push(`<rect width="${width}" height="${height}" fill="${tokens.bg}"/>`);
  parts.push(`<rect x="40" y="40" width="${width - 80}" height="${height - 80}" rx="56" fill="${tokens.surfaceCardElevated}" stroke="${tokens.hairline}" stroke-width="2"/>`);

  // Header: logo, wordmark, year.
  parts.push(logoMark(left, 92, 76));
  parts.push(text("Portfyl", { x: left + 100, y: 146, size: 48, weight: 700, fill: tokens.ink, family: DISPLAY_FONT }));
  parts.push(text(model.year, { x: right, y: 146, size: 48, weight: 700, fill: tokens.muted, anchor: "end", family: DISPLAY_FONT }));

  // Title and the headline number.
  parts.push(text(labels.title, { x: left, y: 258, size: 64, weight: 800, fill: tokens.ink, family: DISPLAY_FONT, maxWidth: inner }));
  parts.push(text(labels.returnLabel, { x: left, y: 336, size: 36, weight: 600, fill: tokens.muted, maxWidth: inner }));
  const hasReturn = model.returnPct !== null;
  const returnFill = !hasReturn ? tokens.muted : model.returnPct >= 0 ? tokens.gain : tokens.loss;
  parts.push(text(formatPercent(model.returnPct, { digits: 1 }), {
    x: left, y: 488, size: 150, weight: 800, fill: returnFill, family: DISPLAY_FONT, maxWidth: inner,
  }));
  parts.push(`<rect x="${left}" y="540" width="${inner}" height="2" rx="1" fill="${tokens.hairline}"/>`);

  // Facts rows: label left, number right.
  let y = 616;
  const factRow = (label, value, { size = 56, fill = tokens.ink } = {}) => {
    parts.push(text(label, { x: left, y, size: 36, weight: 600, fill: tokens.muted, maxWidth: inner * 0.55 }));
    parts.push(text(value, { x: right, y, size, weight: 800, fill, anchor: "end", family: DISPLAY_FONT, maxWidth: inner * 0.42 }));
    y += 66;
  };
  if (model.dividendCount !== null) factRow(labels.payoutsLabel, String(model.dividendCount));
  if (model.amounts?.value) factRow(labels.valueLabel, model.amounts.value);
  if (model.amounts?.dividends) factRow(labels.dividendsLabel, model.amounts.dividends);

  // Weights: ticker, bar, percent. Rows that no longer fit above the footer are
  // dropped from the bottom (the "Other" remainder goes last).
  const footerY = 1196;
  const rowStep = 66;
  const { holdings, other } = model.weights;
  if (holdings.length > 0) {
    y += 8;
    parts.push(text(labels.weightsLabel, { x: left, y, size: 36, weight: 600, fill: tokens.muted, maxWidth: inner }));
    y += 36;
    const maxRows = Math.max(0, Math.floor((footerY - 24 - y) / rowStep));
    // When the rows do not fit, the smallest holdings fold into "Other" so the
    // weights still add up.
    const fits = holdings.length + (other ? 1 : 0) <= maxRows;
    const keep = fits ? holdings : holdings.slice(0, Math.max(0, maxRows - 1));
    const rest = (other ?? 0) + holdings.slice(keep.length).reduce((sum, row) => sum + row.weight, 0);
    const rows = [
      ...keep.map((row, index) => ({ label: row.ticker, weight: row.weight, color: tokens.chart[index], mono: true })),
      ...(rest >= 0.5 && maxRows > 0 ? [{ label: labels.otherLabel, weight: rest, color: tokens.chart[7], mono: false }] : []),
    ];
    const peak = Math.max(...rows.map((row) => row.weight), 1);
    const barX = left + 250;
    const barMax = inner - 250 - 150;
    for (const row of rows) {
      const base = y + 44;
      const label = row.mono ? row.label.slice(0, 9) : row.label;
      parts.push(text(label, {
        x: left, y: base, size: 40, weight: row.mono ? 700 : 600, fill: tokens.ink,
        family: row.mono ? MONO_FONT : BODY_FONT, maxWidth: 230,
      }));
      parts.push(`<rect x="${barX}" y="${base - 30}" width="${barMax}" height="30" rx="15" fill="${tokens.bgSubtle}"/>`);
      const barWidth = Math.max(30, Math.round((row.weight / peak) * barMax));
      parts.push(`<rect x="${barX}" y="${base - 30}" width="${barWidth}" height="30" rx="15" fill="${row.color}"/>`);
      parts.push(text(`${row.weight.toFixed(1)}%`, { x: right, y: base, size: 40, weight: 700, fill: tokens.ink, anchor: "end", family: DISPLAY_FONT }));
      y += rowStep;
    }
  }

  // Footer: domain and the "not advice" note.
  parts.push(`<rect x="${left}" y="${footerY}" width="${inner}" height="2" rx="1" fill="${tokens.hairline}"/>`);
  parts.push(text(YEAR_CARD_DOMAIN, { x: left, y: footerY + 64, size: 48, weight: 800, fill: tokens.brand, family: DISPLAY_FONT }));
  parts.push(text(labels.note, { x: right, y: footerY + 62, size: 32, weight: 600, fill: tokens.muted, anchor: "end", maxWidth: inner - 330 }));

  return [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">`,
    ...parts,
    `</svg>`,
  ].join("");
}
