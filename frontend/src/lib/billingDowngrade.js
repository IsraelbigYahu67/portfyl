import { msg } from "../i18n/I18nProvider";

// What the backend's /billing/downgrade-preview names, in the words the person
// sees. Written with msg() so each label is a translatable literal.
export const CAPABILITY_LABELS = {
  portfolio_analytics: msg("Complete portfolio analytics"),
  dividend_analysis: msg("Dividend analysis"),
  standard_research: msg("Stock research"),
  notification_integrations: msg("Notification integrations"),
  broker_sync: msg("Automatic broker sync"),
  advanced_research: msg("Advanced research"),
  custom_benchmarks: msg("Custom benchmarks"),
  options: msg("Options"),
  polymarket: msg("Polymarket"),
};

export const RESOURCE_LABELS = {
  portfolios: msg("Portfolios"),
  watchlists: msg("Watchlists"),
  alerts: msg("Alerts"),
  broker_connections: msg("Broker connections"),
};

// The fixed reasons /billing/cancel accepts, in display order.
export const CANCEL_REASONS = [
  ["too_expensive", msg("It is too expensive")],
  ["unused", msg("I do not use it enough")],
  ["missing_features", msg("A feature I need is missing")],
  ["switched_service", msg("I switched to another tool")],
  ["too_complex", msg("It is too complicated")],
  ["low_quality", msg("The quality did not meet my expectations")],
  ["customer_service", msg("Support did not help me")],
  ["other", msg("Another reason")],
];

export const COMMENT_MAX_LENGTH = 500;
