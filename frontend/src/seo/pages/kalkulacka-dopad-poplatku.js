// Fee impact calculator (growth plan G1, calculator 2). Czech only for now
// (owner decision D6). No broker fee table: the visitor types their own fees.
// targetQuery still needs the keyword check with the Sklik keyword tool and
// Search Console before it is final.
export default {
  path: "/kalkulacky/dopad-poplatku/",
  language: "cs",
  group: "kalkulacka-dopad-poplatku", // hreflang group shared with /en/calculators/fee-impact/
  title: "Kalkulačka dopadu poplatků na investice (TER, platforma)",
  heading: "Kalkulačka dopadu poplatků na investice",
  description: "Kolik vás za desítky let stojí poplatek fondu TER, poplatek platformy a přeměna měny? Zadejte vklady a poplatky a porovnejte investici s poplatky a bez nich. Zdarma.",
  targetQuery: "vliv poplatků na investice kalkulačka TER (kolik korun stojí poplatky za 20 let)",
  lastmod: "2026-11-29",
  body: "kalkulacka-dopad-poplatku",
};
