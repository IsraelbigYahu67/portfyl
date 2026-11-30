// The public help-centre articles (growth plan G2) that the app links to, in one
// place so no URL is scattered through the code. The slugs are the Czech
// articles' paths under /napoveda/ (src/seo/pages/napoveda-<slug>.js). The link
// is absolute because the app and the public site are separate bundles.
import { msg } from "../i18n/I18nProvider";

export const HELP_CENTRE_ORIGIN = "https://portfyl.com";

export const HELP_ARTICLES = Object.freeze({
  importPreview: { slug: "import-csv-nahled-a-vraceni", label: msg("How the import preview and undo work") },
  unsupportedBroker: { slug: "nepodporovany-broker", label: msg("Broker not supported? What you can do") },
  t212Api: { slug: "pripojeni-trading-212-pres-api", label: msg("Trading 212 API key: help and troubleshooting") },
  multiplePortfolios: { slug: "vice-portfolii", label: msg("How several portfolios work") },
  currencies: { slug: "jak-portfyl-prepocitava-meny", label: msg("How Portfyl converts currencies") },
});

// The landing page footer links the help centre index with this text.
export const HELP_CENTRE_LABEL = msg("Help centre");

export const helpArticleUrl = (article) => `${HELP_CENTRE_ORIGIN}/napoveda/${HELP_ARTICLES[article].slug}/`;
