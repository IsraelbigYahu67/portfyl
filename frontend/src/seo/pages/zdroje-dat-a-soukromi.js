// Metadata of /zdroje-dat-a-soukromi/ (contract: seo/pages/index.js).
// Trust page, not a query target: it exists so the other pages and the footer
// have a plain-language answer to "where does the data come from and what do you
// keep about me". Czech original of the /en/data-sources-and-privacy/ sibling
// (same `group`). Every claim was re-checked against the code and the legal
// texts on 2026-12-14 (draft: docs/seo/content-drafts/zdroje-dat-a-soukromi.md).
// It names no market-data vendor and no hosting region on purpose, and it does
// not say whether product analytics is switched on, only that it needs consent.
// When the privacy policy, the retention periods (backend/data_retention.py,
// backend/trials.py) or the deletion flow change, change the body and the
// lastmod here, and the English page with it.
export default {
  path: "/zdroje-dat-a-soukromi/",
  language: "cs",
  group: "data-sources-privacy",
  title: "Zdroje dat a soukromí: co Portfyl ukládá a odkud čerpá",
  description: "Odkud Portfyl bere ceny a kurzy, jaká data od brokera ukládá, jak chrání API klíče a jak účet okamžitě smažete. Shrnutí bez právničiny.",
  heading: "Odkud Portfyl bere data a jak chrání ta vaše",
  targetQuery: "žádný (stránka důvěry, ne cíl vyhledávání); odkazují na ni ostatní stránky a patička",
  lastmod: "2026-12-14",
  body: "zdroje-dat-a-soukromi",
  adviceNote: false,
};
