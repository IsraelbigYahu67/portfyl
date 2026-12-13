// Human-readable quote freshness for the price fields the backend attaches to
// /portfolio/summary (prices_as_of, price_delay_minutes, price_source,
// prices_fetched_at) and to each /portfolio/holdings row (price_status,
// price_as_of, price_source, price_fetched_at). These fields are provider-
// neutral (see "Last known price" in docs/architecture/hubs/Market data.md):
// a future market-data vendor fills the same ones and nothing here changes.
// `last_known` = the provider stopped answering; the price is the last one it
// gave, fetched at price_fetched_at, and the UI always shows that time.
// `locale`/`timeZone` exist for deterministic tests; the app uses the browser's.
// `t` is the i18n translate function (English when omitted); the strings are
// marked with msg() so i18n/messages.test.js finds them.

import { languageLocale } from "./format";

const msg = (text) => text;
const english = (text, vars) => text.replace(/\{(\w+)\}/g, (m, key) => (vars && key in vars ? String(vars[key]) : m));

const STATUS_TEXT = {
  live: msg("real-time"),
  delayed: msg("delayed"),
  closed: msg("market closed"),
  stale: msg("price is out of date"),
  last_known: msg("last known price, provider not responding"),
  unknown: msg("quote time unavailable"),
};

function formatQuoteTime(iso, { locale = languageLocale(), timeZone } = {}) {
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms)) return null;
  return new Intl.DateTimeFormat(locale, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZone,
  }).format(new Date(ms));
}

export function priceFreshnessLine(summary, opts = {}) {
  if (!summary || !summary.holdings_count || !("prices_as_of" in summary)) return null;
  const t = opts.t ?? english;
  const source = summary.price_source || t("market data provider");
  const fetchedTime = summary.prices_fetched_at ? formatQuoteTime(summary.prices_fetched_at, opts) : null;
  if (fetchedTime) {
    return t("Prices from {source} are not updating · showing last known prices fetched {time}", {
      source,
      time: fetchedTime,
    });
  }
  const quoteTime = summary.prices_as_of ? formatQuoteTime(summary.prices_as_of, opts) : null;
  if (!quoteTime) return t("Prices from {source} · quote time unavailable", { source });
  if (summary.price_delay_minutes > 0) {
    return t("Prices from {source} · delayed up to {minutes} min · last quote {time}", {
      source,
      minutes: summary.price_delay_minutes,
      time: quoteTime,
    });
  }
  return t("Prices from {source} · last quote {time}", { source, time: quoteTime });
}

export function priceFreshnessTitle(holding, opts = {}) {
  if (!holding?.price_status) return null;
  const t = opts.t ?? english;
  const source = holding.price_source || t("market data provider");
  if (holding.price_status === "missing") {
    return t("{source} · no current price; this holding is valued at 0", { source });
  }
  const status = STATUS_TEXT[holding.price_status];
  const parts = [source, status ? t(status) : holding.price_status];
  const fetchedTime =
    holding.price_status === "last_known" && holding.price_fetched_at
      ? formatQuoteTime(holding.price_fetched_at, opts)
      : null;
  if (fetchedTime) parts.push(t("fetched {time}", { time: fetchedTime }));
  const quoteTime = holding.price_as_of ? formatQuoteTime(holding.price_as_of, opts) : null;
  if (quoteTime) parts.push(t("last quote {time}", { time: quoteTime }));
  return [...new Set(parts)].join(" · ");
}

const PROBLEM_STATUSES = new Set(["missing", "stale", "last_known"]);

export const hasPriceProblem = (holding) => PROBLEM_STATUSES.has(holding?.price_status);

// The short badge next to a price with a problem. A last known price carries
// its fetch time, so a phone (no hover title) still sees how old it is.
export function priceProblemLabel(holding, opts = {}) {
  const t = opts.t ?? english;
  if (holding?.price_status === "missing") return t(msg("no price"));
  if (holding?.price_status === "last_known") {
    const time = holding.price_fetched_at ? formatQuoteTime(holding.price_fetched_at, opts) : null;
    return time ? t(msg("last known price {time}"), { time }) : t(STATUS_TEXT.last_known);
  }
  return t(msg("out of date"));
}
