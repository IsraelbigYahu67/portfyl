// Link from the app to a public help-centre article. Cloud only: the local
// edition has no public site behind it, so it renders nothing there (the
// manifest decides, see editions/cloud.jsx and editions/local.jsx).
import { ExternalLink } from "lucide-react";
import { EDITION_HELP_LINKS } from "@edition-manifest";
import { useT } from "../i18n/I18nProvider";
import { HELP_ARTICLES, helpArticleUrl } from "../lib/helpArticles";

export default function HelpLink({ article, className = "" }) {
  const t = useT();
  if (!EDITION_HELP_LINKS || !HELP_ARTICLES[article]) return null;
  return (
    <a
      href={helpArticleUrl(article)}
      target="_blank"
      rel="noopener noreferrer"
      className={`inline-flex items-center gap-1 rounded text-xs font-medium text-brand underline underline-offset-2 hover:text-brand-hover ${className}`}
    >
      {t(HELP_ARTICLES[article].label)}
      <ExternalLink size={12} aria-hidden="true" className="shrink-0" />
      <span className="sr-only">{t("(opens in a new tab)")}</span>
    </a>
  );
}
