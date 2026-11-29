// Index of the Czech help centre (growth plan G2). Its body lists the help
// articles from the registry by path prefix (/napoveda/), so nothing here names
// them. A plain list that does not touch a decision, so no "not investment
// advice" note.
//
// MAINTENANCE RULE: a change that alters a procedure described in the app
// updates the matching help article (its text and its `lastmod`) in the same PR.
// This applies to every article registered under /napoveda/.
export default {
  path: "/napoveda/",
  language: "cs",
  title: "Nápověda Portfylu: import, synchronizace a výpočty",
  heading: "Nápověda Portfylu",
  description: "Návody k Portfylu krok za krokem: připojení Trading 212 přes API, import CSV, dividendy, měny, více portfolií a vysvětlení, proč se výnos liší od brokera.",
  targetQuery: "nápověda portfyl návody import portfolia trading 212 dividendy (rozcestník help centra)",
  lastmod: "2026-11-29",
  body: "napoveda",
  adviceNote: false,
};
