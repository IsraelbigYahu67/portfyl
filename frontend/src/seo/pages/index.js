// The registry of public content pages (guides, broker and feature pages,
// explainers, trust pages) on portfyl.com. A page goes in only after a person
// has written and reviewed it: nothing here is a placeholder. Drafts that still
// wait for owner input live in docs/seo/content-drafts/ and are not registered.
//
// Adding a page is three steps, and nothing else needs a second copy:
//
//   1. Body: `src/pages/content/bodies/<name>.jsx`, a default-exported React
//      component with the article text. It renders into <ContentPage>, which
//      already provides the single <h1> (from `heading`), the header with the
//      language links, the "last updated" line, the "not investment advice"
//      note, the call to action and the footer with the legal links. The body
//      uses plain h2/h3/p/ul/ol/table/figure elements and no h1. No
//      inline <script>, no hex colors, no copy for chrome the layout owns.
//
//   2. Metadata: `src/seo/pages/<name>.js`, a default export (plain data):
//        path         "/sledovani-portfolia-trading-212/"  Czech, no prefix;
//                     "/en/..." English, "/de/..." German. Lowercase words
//                     joined by "-", one or two levels, ends in "/", no dot,
//                     not an app path (see RESERVED_FIRST_SEGMENTS).
//        language     "cs" | "en" | "de", and it must match the path prefix.
//        title        10-70 characters, unique, the search result headline.
//        description  110-165 characters, the snippet. Claims limited to what
//                     the product does in cloud: no Tax Report, no Screener.
//        targetQuery  the search query and intent the page answers, so the
//                     keyword decision stays reviewable (plan section 5, Wave 2).
//        lastmod      "YYYY-MM-DD", the day the text last changed in substance
//                     (sitemap <lastmod>, "updated" line, Article dateModified).
//        body         "<name>" -- the file name in step 1, without extension.
//        heading      optional H1 text when it should differ from `title`.
//        group        optional hreflang group. Versions of one page in several
//                     languages share a group (one page per language). Left
//                     out, the page is its own group: it points hreflang at
//                     itself and x-default at itself.
//        ogImage      optional site-relative image, default
//                     /og/portfyl-<language>.jpg (1200x630).
//        noindex      optional, default false. true still prerenders the page
//                     but adds <meta name="robots" content="noindex, nofollow">
//                     and keeps it out of sitemap.xml and hreflang.
//        adviceNote   optional, default true: the "not investment advice" note.
//                     Set false only on pages that do not touch decisions.
//
//   3. Register it below: `import page from "./<name>";` and add it to
//      CONTENT_PAGES.
//
// `src/seo/contentPages.js` validates every entry, and `npm run build:cloud`
// fails on a bad one. Prerender, sitemap.xml, robots.txt, hreflang and the
// backend all read this one list through `src/seo/publicPages.js`. Tests use
// fixture pages passed in as an override; never add one here.
import sledovaniPortfoliaTrading212 from "./sledovani-portfolia-trading-212";
import sledovaniDividend from "./sledovani-dividend";
import yieldOnCost from "./yield-on-cost";
import rozlozeniPortfolia from "./rozlozeni-portfolia";
import vykonnostPortfoliaVsBenchmark from "./vykonnost-portfolia-vs-benchmark";
import porovnaniPortfoliaSIndexem from "./porovnani-portfolia-s-indexem";
import enTrading212PortfolioTracker from "./en-trading-212-portfolio-tracker";
import enDividendTracker from "./en-dividend-tracker";
import enYieldOnCost from "./en-yield-on-cost";
import enPortfolioAllocation from "./en-portfolio-allocation";
import enPortfolioVsBenchmark from "./en-portfolio-vs-benchmark";
import enComparePortfolioToIndex from "./en-compare-portfolio-to-index";
import metodikaVypoctu from "./metodika-vypoctu";
import twrVsXirr from "./twr-vs-xirr";
import enHowPortfylCalculatesReturns from "./en-how-portfyl-calculates-returns";
import enTwrVsXirr from "./en-twr-vs-xirr";
import kalkulackaSlozeneUroceni from "./kalkulacka-slozene-uroceni";
import kalkulackaDopadPoplatku from "./kalkulacka-dopad-poplatku";
import kalkulackaXirr from "./kalkulacka-xirr";
import kalkulacky from "./kalkulacky";
import napovedaPripojeniTrading212PresApi from "./napoveda-pripojeni-trading-212-pres-api";
import napovedaImportCsvNahledAVraceni from "./napoveda-import-csv-nahled-a-vraceni";
import napovedaProcSeVynosLisiOdBrokera from "./napoveda-proc-se-vynos-lisi-od-brokera";
import napovedaJakPortfylPocitaDividendy from "./napoveda-jak-portfyl-pocita-dividendy";
import napovedaJakPortfylPrepocitavaMeny from "./napoveda-jak-portfyl-prepocitava-meny";
import napovedaVicePortfolii from "./napoveda-vice-portfolii";
import napovedaNepodporovanyBroker from "./napoveda-nepodporovany-broker";
import napoveda from "./napoveda";
import kalkulackaRenta from "./kalkulacka-renta";
import kalkulackaVlivKurzu from "./kalkulacka-vliv-kurzu";
import kalkulackaReinvesticeDividend from "./kalkulacka-reinvestice-dividend";
import calculatorCompoundInterest from "./calculator-compound-interest";
import calculatorFeeImpact from "./calculator-fee-impact";
import calculatorXirr from "./calculator-xirr";
import calculators from "./calculators";
import zdrojeDatASoukromi from "./zdroje-dat-a-soukromi";
import enDataSourcesAndPrivacy from "./en-data-sources-and-privacy";
import oNas from "./o-nas";
import enAbout from "./en-about";
// HELD (2026-12-17): S12 comparison pages wait for the legal reading (plan
// co-udelat-majitel M2, CHECK.md 9.14). Files stay in the repo; to release them
// uncomment these imports and the four entries at the end of CONTENT_PAGES, and
// drop the "!" patterns in pages/content/ContentRoute.jsx.
// import porovnaniPortfylVsSnowballAnalytics from "./porovnani-portfyl-vs-snowball-analytics";
// import porovnaniPortfylVsSharesight from "./porovnani-portfyl-vs-sharesight";
// import porovnaniPortfylVsParqet from "./porovnani-portfyl-vs-parqet";
// import alternativyKeSnowballAnalytics from "./alternativy-ke-snowball-analytics";

export const CONTENT_PAGES = [
  sledovaniPortfoliaTrading212,
  sledovaniDividend,
  yieldOnCost,
  rozlozeniPortfolia,
  vykonnostPortfoliaVsBenchmark,
  porovnaniPortfoliaSIndexem,
  enTrading212PortfolioTracker,
  enDividendTracker,
  enYieldOnCost,
  enPortfolioAllocation,
  enPortfolioVsBenchmark,
  enComparePortfolioToIndex,
  metodikaVypoctu,
  twrVsXirr,
  enHowPortfylCalculatesReturns,
  enTwrVsXirr,
  kalkulackaSlozeneUroceni,
  kalkulackaDopadPoplatku,
  kalkulackaXirr,
  kalkulacky,
  napovedaPripojeniTrading212PresApi,
  napovedaImportCsvNahledAVraceni,
  napovedaProcSeVynosLisiOdBrokera,
  napovedaJakPortfylPocitaDividendy,
  napovedaJakPortfylPrepocitavaMeny,
  napovedaVicePortfolii,
  napovedaNepodporovanyBroker,
  napoveda,
  kalkulackaRenta,
  kalkulackaVlivKurzu,
  kalkulackaReinvesticeDividend,
  calculatorCompoundInterest,
  calculatorFeeImpact,
  calculatorXirr,
  calculators,
  zdrojeDatASoukromi,
  enDataSourcesAndPrivacy,
  oNas,
  enAbout,
  // HELD, see the note above the imports:
  // porovnaniPortfylVsSnowballAnalytics,
  // porovnaniPortfylVsSharesight,
  // porovnaniPortfylVsParqet,
  // alternativyKeSnowballAnalytics,
];
