// Index of the free calculators (growth plan G1). Its body lists the calculators
// from the registry by path prefix, so nothing here names them. A plain list
// that does not touch a decision, so no "not investment advice" note.
// targetQuery still needs the keyword check before it is final.
export default {
  path: "/kalkulacky/",
  language: "cs",
  title: "Investiční kalkulačky zdarma: úročení, poplatky, XIRR",
  heading: "Investiční kalkulačky",
  description: "Zdarma a bez registrace: složené úročení, dopad poplatků, XIRR, kolik potřebuji na život z portfolia, vliv kurzu a reinvestice dividend. Čísla zadáte sami.",
  targetQuery: "investiční kalkulačky zdarma (rozcestník kalkulaček pro investory do akcií a ETF)",
  lastmod: "2026-11-29",
  body: "kalkulacky",
  group: "kalkulacky-index", // the English index (W2-c2) uses the same string, so hreflang links the two
  adviceNote: false,
};
