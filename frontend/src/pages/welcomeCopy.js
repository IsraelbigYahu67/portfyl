export const LANGUAGE_KEY = "portfyl_landing_language";
// Each language has its own URL (lib/routes.js LANDING_PATHS). `suggestion`
// and `dismiss` are shown, in that language, to a visitor whose preferred
// language differs from the page they landed on.
export const LANGUAGES = [
  { code: "cs", label: "CZ", name: "Čeština", action: "Pokračovat česky", suggestion: "Tato stránka je dostupná i v češtině.", dismiss: "Zavřít" },
  { code: "en", label: "EN", name: "English", action: "Continue in English", suggestion: "This page is also available in English.", dismiss: "Dismiss" },
  { code: "de", label: "DE", name: "Deutsch", action: "Auf Deutsch fortfahren", suggestion: "Diese Seite gibt es auch auf Deutsch.", dismiss: "Schließen" },
];

// Shape of one language (all three must stay in step):
//   features[]   { title, text, images: [LANDING_IMAGES key...], alts: [alt per image] }.
//                A feature whose first picture exists is shown as a row with its
//                screenshots, the others as a short text column.
//   features[].demo  which live mini demo sits under the feature
//                (components/landing/miniDemoRegistry.js MINI_DEMO_KINDS).
//   miniDemo     frame labels plus the labels of the five demos; same keys in
//                all three languages (Welcome.test.jsx compares them).
//   steps[]      { title, text }, dataFacts[] strings.
//   questions[]  { q, a, aOpen?, signupOnly? }. `aOpen` replaces `a` and
//                `signupOnly` hides the question, unless signup is open
//                (VITE_PUBLIC_SIGNUP), because the trial exists only then.
// Never mention Tax Report, Screener, Options or Polymarket here (plan
// 2026-11-15, Global Constraints), nor the US brokers dropped on 2026-11-15.
export const COPY = {
  cs: {
    title: "Portfyl — Všechny akcie a ETF v jednom přehledu", skip: "Přejít na obsah", home: "Portfyl, úvod", navigation: "Hlavní navigace",
    menu: "Menu", menuNavigation: "Navigace v telefonu", language: "Jazyk stránky",
    nav: ["Funkce", "Brokeři", "Ceník", "Časté otázky"], login: "Přihlásit se",
    status: ["Uzavřená beta.", "Ukázky funkcí jsou otevřené všem."],
    heading: "Všechny akcie a ETF v jednom přehledu.",
    lead: "Portfyl načte obchody od vašeho brokera a spočítá výkonnost, rozložení a dividendy celého portfolia. Bez tabulek v Excelu.",
    trialCta: "Vyzkoušet Pro zdarma", trialCtaShort: "Vyzkoušet zdarma", trialNote: "Nový účet získá 10 dní plánu Pro zdarma, bez platební karty. Zkušební období je jedno na osobu.",
    examplesCta: "Vyzkoušet ukázky", examplesCtaShort: "Ukázky", examplesNote: "Bez registrace. Vymyšlená čísla.",
    heroAlt: "Screenshot Portfylu: vývoj výkonnosti testovacího portfolia",
    caption: "Obrazovka aplikace s testovacím portfoliem; křivka vychází z historických tržních cen. Obrázek ukazuje anglické rozhraní.",
    brokers: { api: "Napojení přes API", file: "Import ze souboru", custom: "vlastní CSV" },
    brokerCheck: {
      title: "Nevidíte svého brokera?", placeholder: "Např. XTB, Trading 212…",
      supported: "{name} podporujeme. Svoje data nahrajete hned po registraci.", signup: "Založit účet zdarma", examples: "Vyzkoušet ukázky",
      betaNote: "Portfyl je teď v uzavřené betě. Ukázky u funkcí si ale můžete vyzkoušet hned.",
      unsupported: "{name} zatím neumíme načíst. Podívejte se aspoň na ukázkové portfolio.",
    },
    featuresHeading: "Co v Portfylu uvidíte",
    features: [
      {
        title: "Rozložení podle pozic, sektorů a měn",
        demo: "allocation",
        text: "U každé pozice vidíte její váhu a hodnotu. Hned poznáte, jestli vám jedna akcie nebo jeden sektor netvoří příliš velkou část portfolia.",
        images: ["sectors", "phoneAllocation", "phoneDashboard"],
        alts: ["Screenshot Portfylu: rozložení portfolia podle sektorů a měn", "Screenshot Portfylu v telefonu: rozložení pozic", "Screenshot Portfylu v telefonu: přehled portfolia"],
      },
      {
        title: "Detail každé akcie",
        demo: "stock",
        text: "Cena, P/E, zisk na akcii, dividendový výnos a roční rozpětí vedle sebe. Ocenění počítáme z pětiletého průměru P/E, ne z jednoho dne.",
        images: ["valuation"],
        alts: ["Screenshot Portfylu: vývoj P/E za pět let s průměrnou čárou"],
      },
      {
        title: "Výkonnost proti indexům",
        demo: "performance",
        text: "Porovnejte svůj výsledek s S&P 500, NASDAQ 100 nebo STOXX 50 za týden, rok i celou historii.",
        images: ["analytics"],
        alts: ["Screenshot Portfylu: výkonnost portfolia proti indexům"],
      },
      {
        title: "Dividendy měsíc po měsíci",
        demo: "dividends",
        text: "Kolik přišlo, od koho a jak příjem roste. Částky jsou v čisté výši, po srážce u zdroje.",
        images: ["dividends"],
        alts: ["Screenshot Portfylu: dividendy po měsících"],
      },
      {
        title: "Více portfolií, jedna měna",
        demo: "portfolios",
        text: "Účty u různých brokerů vedle sebe. Vše přepočtené do měny, kterou si zvolíte.",
        images: [],
        alts: [],
      },
    ],
    // Live mini demos under each feature (components/landing/MiniDemoSlot.jsx).
    // badge, disclaimer, loading and unavailable sit in the prerendered
    // HTML, so they hold no digit; the rest shows only in the live demo.
    miniDemo: {
      badge: "Ukázkové portfolio", disclaimer: "Vymyšlená čísla, ne skutečné výnosy.",
      loading: "Ukázka se načítá.", unavailable: "Ukázku se nepodařilo načíst. Zkuste stránku obnovit.",
      allocation: {
        title: "Rozložení portfolia", groupingAria: "Seskupit podle",
        groupings: { holdings: "Pozice", sectors: "Sektory", currencies: "Měny" },
        tableCaption: "Rozložení ukázkového portfolia", columns: { name: "Název", value: "Hodnota", weight: "Váha" },
      },
      stock: {
        pickAria: "Vybrat akcii", pe: "P/E", fivePe: "Pětiletý průměr P/E", forwardPe: "Předpokládané P/E", vsAverage: "P/E proti průměru",
        historyTitle: "Vývoj P/E za pět let", tableCaption: "P/E ukázkové akcie po čtvrtletích",
        disclaimer: "Ocenění vychází z pětiletého průměru P/E, ne z dnešní hodnoty.",
      },
      performance: {
        title: "Výkonnost portfolia", modeAria: "Zobrazit jako", modes: { value: "Hodnota", growth: "Růst" },
        totalReturn: "Výnos portfolia", benchmarkReturn: "Výnos indexu S&P 500",
        tableCaption: "Měsíční vývoj ukázkového portfolia a indexu", columns: { date: "Měsíc", value: "Portfolio", benchmark: "S&P 500" },
      },
      dividends: {
        viewAria: "Zobrazit dividendy", received: "Přijaté", upcoming: "Očekávané", receivedTotal: "Přijato celkem", upcomingTotal: "Očekáváno celkem",
        tableCaption: "Dividendy ukázkového portfolia po měsících", columns: { month: "Měsíc", amount: "Částka" },
      },
      portfolios: {
        currencyAria: "Měna zobrazení", portfolioNames: { long: "Dlouhodobé", dividend: "Dividendové", growth: "Růstové" },
        ratesNote: "Pevný ukázkový kurz: 1 EUR = 25 Kč, 1 USD = 23 Kč.",
        tableCaption: "Ukázková portfolia", columns: { name: "Portfolio", value: "Hodnota", weight: "Podíl" },
      },
    },
    howHeading: "Jak dostanete svá data dovnitř",
    steps: [
      { title: "Vyberte brokera", text: "Trading 212, IBKR a eToro připojíte klíčem API. U ostatních nahrajete export, který si stáhnete z jejich webu.", image: "onboardingBrokers", alt: "Screenshot Portfylu: výběr brokera" },
      { title: "Zkontrolujte náhled", text: "Před uložením ukážeme, co se chystá přidat, a označíme obchody, které už v portfoliu máte.", image: "importPreview", alt: "Screenshot Portfylu: náhled importu s označenými duplicitami" },
      { title: "Potvrďte", text: "Přehled je hotový během chvíle. Import můžete do 24 hodin vrátit zpět.", image: null, alt: "" },
    ],
    factsHeading: "Co se děje s vašimi daty",
    dataFacts: [
      "Portfyl data od brokera jen čte. Obchodovat ani převádět peníze neumí.",
      "Klíče k brokerům ukládáme šifrovaně.",
      "Vaše portfolio vidíte jen vy. Účet i data můžete kdykoli smazat.",
    ],
    pricing: {
      heading: "Ceník", note: "Platí se měsíčně, ceny jsou včetně DPH. Zrušit můžete kdykoli.",
      trial: "Nový účet získá 10 dní plánu Pro zdarma, bez platební karty. Zkušební období je jedno na osobu.", perMonth: "/ měsíc",
      plans: [
        { name: "Free", features: ["1 portfolio", "Neomezeně pozic a transakcí", "3 upozornění", "Import ze souborů"] },
        { name: "Investor", features: ["5 portfolií", "2 napojení na brokery", "Kompletní analytika", "Synchronizace jednou denně"] },
        { name: "Pro", features: ["15 portfolií", "5 napojení na brokery", "Vlastní srovnávací indexy", "Synchronizace každých 6 hodin"] },
      ],
    },
    faqHeading: "Časté otázky",
    questions: [
      {
        q: "Můžu si Portfyl vyzkoušet už teď?",
        a: "Ano. U každé funkce je ukázka na vymyšlených datech a nepotřebujete k ní účet. Registrace jsou zatím jen na pozvánku.",
        aOpen: "Ano. U každé funkce je ukázka na vymyšlených datech a nepotřebujete k ní účet. Vlastní účet si založíte zdarma. Nový účet získá 10 dní plánu Pro zdarma, bez platební karty; zkušební období je jedno na osobu a nemusí se poskytnout například při opakovaném použití stejného e-mailu, sítě nebo účtu u brokera.",
      },
      { q: "Umí Portfyl za mě obchodovat?", a: "Ne. Portfyl data od brokera pouze čte a zobrazuje. Nákupy a prodeje děláte dál u svého brokera." },
      { q: "Co když můj broker v seznamu není?", a: "Transakce můžete nahrát ve vlastním souboru CSV. Další brokery průběžně přidáváme." },
      { q: "Je Portfyl investiční poradenství?", a: "Ne. Portfyl ukazuje vaše vlastní data a veřejné údaje o firmách. Rozhodnutí zůstávají na vás." },
      { q: "Co se stane po skončení zkušebního období?", a: "Účet přejde na plán Free. Data zůstanou, jen nad limit Free budou pouze ke čtení.", signupOnly: true },
    ],
    closing: "Podívejte se, jak vypadá portfolio v Portfylu.",
    footer: { tagline: "Přehled investičního portfolia pro akcie a ETF.", product: "Produkt", legal: "Právní", contact: "Kontakt", examples: "Ukázky", help: "Nápověda",
      guides: "Průvodci",
      guideLinks: [
        ["/kalkulacky/", "Investiční kalkulačky"],
        ["/sledovani-portfolia-trading-212/", "Sledování portfolia Trading 212"],
        ["/sledovani-dividend/", "Sledování dividend"],
        ["/yield-on-cost/", "Yield on cost"],
        ["/rozlozeni-portfolia/", "Rozložení portfolia"],
        ["/vykonnost-portfolia-vs-benchmark/", "Výkonnost vs benchmark"],
        ["/porovnani-portfolia-s-indexem/", "Porovnání s indexem"],
        ["/twr-vs-xirr/", "TWR vs XIRR"],
        ["/metodika-vypoctu/", "Metodika výpočtu"],
        ["/zdroje-dat-a-soukromi/", "Zdroje dat a soukromí"],
        ["/o-nas/", "O nás"],
      ],
    },
    legal: [["terms", "Obchodní podmínky"], ["privacy", "Ochrana osobních údajů"], ["security", "Zabezpečení"]], legalLanguage: "cs", legalNavigation: "Právní dokumenty",
  },
  en: {
    title: "Portfyl — All your stocks and ETFs in one view", skip: "Skip to content", home: "Portfyl, home", navigation: "Main navigation",
    menu: "Menu", menuNavigation: "Phone navigation", language: "Page language",
    nav: ["Features", "Brokers", "Pricing", "FAQ"], login: "Log in",
    status: ["Closed beta.", "The feature examples are open to everyone."],
    heading: "All your stocks and ETFs in one view.",
    lead: "Portfyl reads the trades from your broker and calculates performance, allocation and dividends for the whole portfolio. No spreadsheets.",
    trialCta: "Try Pro free", trialCtaShort: "Try it free", trialNote: "New accounts get 10 days of the Pro plan for free, no card needed. One trial per person.",
    examplesCta: "Try the live examples", examplesCtaShort: "Examples", examplesNote: "No sign-up. Made-up numbers.",
    heroAlt: "Portfyl screenshot: performance of a test portfolio",
    caption: "A screen from the app with a test portfolio; the curve is based on historical market prices. The picture shows the English interface.",
    brokers: { api: "Connected through the API", file: "Import from a file", custom: "your own CSV" },
    brokerCheck: {
      title: "Don't see your broker?", placeholder: "e.g. XTB, Trading 212…",
      supported: "{name} is supported. You can bring your data right after signing up.", signup: "Create a free account", examples: "Try the live examples",
      betaNote: "Portfyl is in private beta right now, but you can try the examples under each feature straight away.",
      unsupported: "We can't read {name} yet. Take a look at the sample portfolio instead.",
    },
    featuresHeading: "What you will see in Portfyl",
    features: [
      {
        title: "Allocation by position, sector and currency",
        demo: "allocation",
        text: "For each position you see its weight and value. You can tell at once if one stock or one sector makes up too much of your portfolio.",
        images: ["sectors", "phoneAllocation", "phoneDashboard"],
        alts: ["Portfyl screenshot: portfolio breakdown by sector and currency", "Portfyl screenshot on a phone: allocation by position", "Portfyl screenshot on a phone: portfolio overview"],
      },
      {
        title: "Detail of every stock",
        demo: "stock",
        text: "Price, P/E, earnings per share, dividend yield and the yearly range side by side. We value a stock against its five-year average P/E, not a single day.",
        images: ["valuation"],
        alts: ["Portfyl screenshot: five-year P/E history with the average line"],
      },
      {
        title: "Performance against indexes",
        demo: "performance",
        text: "Compare your result with the S&P 500, NASDAQ 100 or STOXX 50 over a week, a year or the whole history.",
        images: ["analytics"],
        alts: ["Portfyl screenshot: portfolio performance against indexes"],
      },
      {
        title: "Dividends month by month",
        demo: "dividends",
        text: "How much came in, from whom, and how your income is growing. Amounts are shown net, after withholding at source.",
        images: ["dividends"],
        alts: ["Portfyl screenshot: dividends by month"],
      },
      {
        title: "Several portfolios, one currency",
        demo: "portfolios",
        text: "Accounts at different brokers side by side. Everything converted into the currency you choose.",
        images: [],
        alts: [],
      },
    ],
    miniDemo: {
      badge: "Sample portfolio", disclaimer: "Made-up numbers, not real returns.",
      loading: "The example is loading.", unavailable: "The example could not be loaded. Try reloading the page.",
      allocation: {
        title: "Portfolio allocation", groupingAria: "Group by",
        groupings: { holdings: "Positions", sectors: "Sectors", currencies: "Currencies" },
        tableCaption: "Allocation of the sample portfolio", columns: { name: "Name", value: "Value", weight: "Weight" },
      },
      stock: {
        pickAria: "Choose a stock", pe: "P/E", fivePe: "Five-year average P/E", forwardPe: "Forward P/E", vsAverage: "P/E against the average",
        historyTitle: "P/E over five years", tableCaption: "P/E of the sample stock by quarter",
        disclaimer: "The valuation uses the five-year average P/E, not today's value.",
      },
      performance: {
        title: "Portfolio performance", modeAria: "Show as", modes: { value: "Value", growth: "Growth" },
        totalReturn: "Portfolio return", benchmarkReturn: "S&P 500 return",
        tableCaption: "Monthly progress of the sample portfolio and the index", columns: { date: "Month", value: "Portfolio", benchmark: "S&P 500" },
      },
      dividends: {
        viewAria: "Show dividends", received: "Received", upcoming: "Expected", receivedTotal: "Received in total", upcomingTotal: "Expected in total",
        tableCaption: "Dividends of the sample portfolio by month", columns: { month: "Month", amount: "Amount" },
      },
      portfolios: {
        currencyAria: "Display currency", portfolioNames: { long: "Long-term", dividend: "Dividend", growth: "Growth" },
        ratesNote: "Fixed sample rate: 1 EUR = 25 CZK, 1 USD = 23 CZK.",
        tableCaption: "Sample portfolios", columns: { name: "Portfolio", value: "Value", weight: "Share" },
      },
    },
    howHeading: "How your data gets in",
    steps: [
      { title: "Choose your broker", text: "Trading 212, IBKR and eToro connect with an API key. For the others you upload an export that you download from their website.", image: "onboardingBrokers", alt: "Portfyl screenshot: choosing a broker" },
      { title: "Check the preview", text: "Before saving, we show what is about to be added and mark the trades you already have in the portfolio.", image: "importPreview", alt: "Portfyl screenshot: import preview with duplicates marked" },
      { title: "Confirm", text: "Your overview is ready in a moment. You can undo the import within 24 hours.", image: null, alt: "" },
    ],
    factsHeading: "What happens to your data",
    dataFacts: [
      "Portfyl only reads the data from your broker. It cannot trade or move money.",
      "We store the keys to your brokers encrypted.",
      "Only you can see your portfolio. You can delete your account and data at any time.",
    ],
    pricing: {
      heading: "Pricing", note: "You pay monthly, prices include VAT. You can cancel at any time.",
      trial: "New accounts get 10 days of the Pro plan for free, no card needed. One trial per person.", perMonth: "/ month",
      plans: [
        { name: "Free", features: ["1 portfolio", "Unlimited positions and transactions", "3 alerts", "Import from files"] },
        { name: "Investor", features: ["5 portfolios", "2 broker connections", "Complete analytics", "Sync once a day"] },
        { name: "Pro", features: ["15 portfolios", "5 broker connections", "Custom benchmark indexes", "Sync every 6 hours"] },
      ],
    },
    faqHeading: "Frequently asked questions",
    questions: [
      {
        q: "Can I try Portfyl right now?",
        a: "Yes. Each feature has an example on made-up data, and you need no account for it. Sign-ups are invite-only for now.",
        aOpen: "Yes. Each feature has an example on made-up data, and you need no account for it. You can create your own account for free. New accounts get 10 days of the Pro plan for free, no card needed; there is one trial per person, and it may not be given, for example, when the same e-mail address, network or broker account has already used one.",
      },
      { q: "Can Portfyl trade for me?", a: "No. Portfyl only reads and shows the data from your broker. You still buy and sell at your broker." },
      { q: "What if my broker is not on the list?", a: "You can upload your transactions in your own CSV file. We keep adding more brokers." },
      { q: "Is Portfyl investment advice?", a: "No. Portfyl shows your own data and public company figures. The decisions stay with you." },
      { q: "What happens when the trial ends?", a: "The account moves to the Free plan. Your data stays, only what is over the Free limit becomes read-only.", signupOnly: true },
    ],
    closing: "See what a portfolio looks like in Portfyl.",
    footer: { tagline: "Portfolio overview for stocks and ETFs.", product: "Product", legal: "Legal", contact: "Contact", examples: "Examples",
      guides: "Guides",
      guideLinks: [
        ["/en/calculators/", "Investment calculators"],
        ["/en/trading-212-portfolio-tracker/", "Trading 212 portfolio tracker"],
        ["/en/dividend-tracker/", "Dividend tracker"],
        ["/en/yield-on-cost/", "Yield on cost"],
        ["/en/portfolio-allocation/", "Portfolio allocation"],
        ["/en/portfolio-vs-benchmark/", "Portfolio vs benchmark"],
        ["/en/compare-portfolio-to-index/", "Compare to an index"],
        ["/en/twr-vs-xirr/", "TWR vs XIRR"],
        ["/en/how-portfyl-calculates-returns/", "How we calculate returns"],
        ["/en/data-sources-and-privacy/", "Data sources and privacy"],
        ["/en/about/", "About"],
      ],
    },
    legal: [["terms", "Terms of Service"], ["privacy", "Privacy Policy"], ["security", "Security"]], legalLanguage: "en", legalNavigation: "Legal documents",
  },
  de: {
    title: "Portfyl — Alle Aktien und ETFs in einer Übersicht", skip: "Zum Inhalt springen", home: "Portfyl, Startseite", navigation: "Hauptnavigation",
    menu: "Menü", menuNavigation: "Navigation im Telefon", language: "Sprache der Seite",
    nav: ["Funktionen", "Broker", "Preise", "Häufige Fragen"], login: "Anmelden",
    status: ["Geschlossene Beta.", "Die Funktionsbeispiele stehen allen offen."],
    heading: "Alle Aktien und ETFs in einer Übersicht.",
    lead: "Portfyl liest die Trades von Ihrem Broker ein und berechnet Performance, Aufteilung und Dividenden für das ganze Portfolio. Ohne Excel-Tabellen.",
    trialCta: "Pro kostenlos testen", trialCtaShort: "Kostenlos testen", trialNote: "Neue Konten erhalten 10 Tage den Pro-Tarif gratis, ohne Zahlungskarte. Eine Testphase pro Person.",
    examplesCta: "Beispiele ausprobieren", examplesCtaShort: "Beispiele", examplesNote: "Ohne Registrierung. Erfundene Zahlen.",
    heroAlt: "Portfyl-Screenshot: Entwicklung eines Testportfolios",
    caption: "Ein Bildschirm der App mit einem Testportfolio; die Kurve beruht auf historischen Marktpreisen. Das Bild zeigt die englische Oberfläche.",
    brokers: { api: "Anbindung per API", file: "Import aus einer Datei", custom: "eigene CSV-Datei" },
    brokerCheck: {
      title: "Ihr Broker fehlt?", placeholder: "z. B. XTB, Trading 212…",
      supported: "{name} wird unterstützt. Ihre Daten importieren Sie direkt nach der Registrierung.", signup: "Kostenloses Konto erstellen", examples: "Beispiele ausprobieren",
      betaNote: "Portfyl ist gerade in einer geschlossenen Beta – die Beispiele bei den Funktionen können Sie aber sofort ausprobieren.",
      unsupported: "{name} können wir noch nicht einlesen. Sehen Sie sich stattdessen das Beispielportfolio an.",
    },
    featuresHeading: "Das sehen Sie in Portfyl",
    features: [
      {
        title: "Aufteilung nach Positionen, Branchen und Währungen",
        demo: "allocation",
        text: "Bei jeder Position sehen Sie Gewicht und Wert. So erkennen Sie sofort, ob eine Aktie oder eine Branche einen zu großen Teil Ihres Portfolios ausmacht.",
        images: ["sectors", "phoneAllocation", "phoneDashboard"],
        alts: ["Portfyl-Screenshot: Portfolio nach Branchen und Währungen", "Portfyl-Screenshot im Telefon: Aufteilung nach Positionen", "Portfyl-Screenshot im Telefon: Portfolio-Übersicht"],
      },
      {
        title: "Details zu jeder Aktie",
        demo: "stock",
        text: "Kurs, KGV, Gewinn je Aktie, Dividendenrendite und Jahresspanne nebeneinander. Die Bewertung berechnen wir aus dem Fünfjahresdurchschnitt des KGV, nicht aus einem einzelnen Tag.",
        images: ["valuation"],
        alts: ["Portfyl-Screenshot: KGV der letzten fünf Jahre mit Durchschnittslinie"],
      },
      {
        title: "Performance gegen Indizes",
        demo: "performance",
        text: "Vergleichen Sie Ihr Ergebnis mit dem S&P 500, NASDAQ 100 oder STOXX 50 über eine Woche, ein Jahr oder die ganze Historie.",
        images: ["analytics"],
        alts: ["Portfyl-Screenshot: Portfolio-Performance gegen Indizes"],
      },
      {
        title: "Dividenden Monat für Monat",
        demo: "dividends",
        text: "Wie viel eingegangen ist, von wem und wie Ihr Einkommen wächst. Die Beträge sind netto, nach dem Abzug an der Quelle.",
        images: ["dividends"],
        alts: ["Portfyl-Screenshot: Dividenden nach Monaten"],
      },
      {
        title: "Mehrere Portfolios, eine Währung",
        demo: "portfolios",
        text: "Konten bei verschiedenen Brokern nebeneinander. Alles umgerechnet in die Währung Ihrer Wahl.",
        images: [],
        alts: [],
      },
    ],
    miniDemo: {
      badge: "Beispielportfolio", disclaimer: "Erfundene Zahlen, keine echten Renditen.",
      loading: "Das Beispiel wird geladen.", unavailable: "Das Beispiel konnte nicht geladen werden. Laden Sie die Seite bitte neu.",
      allocation: {
        title: "Aufteilung des Portfolios", groupingAria: "Gruppieren nach",
        groupings: { holdings: "Positionen", sectors: "Branchen", currencies: "Währungen" },
        tableCaption: "Aufteilung des Beispielportfolios", columns: { name: "Bezeichnung", value: "Wert", weight: "Gewicht" },
      },
      stock: {
        pickAria: "Aktie auswählen", pe: "KGV", fivePe: "Fünfjahresdurchschnitt des KGV", forwardPe: "Erwartetes KGV", vsAverage: "KGV gegenüber dem Durchschnitt",
        historyTitle: "KGV über fünf Jahre", tableCaption: "KGV der Beispielaktie nach Quartalen",
        disclaimer: "Die Bewertung nutzt den Fünfjahresdurchschnitt des KGV, nicht den heutigen Wert.",
      },
      performance: {
        title: "Performance des Portfolios", modeAria: "Darstellen als", modes: { value: "Wert", growth: "Wachstum" },
        totalReturn: "Rendite des Portfolios", benchmarkReturn: "Rendite des S&P 500",
        tableCaption: "Monatlicher Verlauf des Beispielportfolios und des Index", columns: { date: "Monat", value: "Portfolio", benchmark: "S&P 500" },
      },
      dividends: {
        viewAria: "Dividenden anzeigen", received: "Erhaltene", upcoming: "Erwartete", receivedTotal: "Insgesamt erhalten", upcomingTotal: "Insgesamt erwartet",
        tableCaption: "Dividenden des Beispielportfolios nach Monaten", columns: { month: "Monat", amount: "Betrag" },
      },
      portfolios: {
        currencyAria: "Anzeigewährung", portfolioNames: { long: "Langfristig", dividend: "Dividenden", growth: "Wachstum" },
        ratesNote: "Fester Beispielkurs: 1 EUR = 25 CZK, 1 USD = 23 CZK.",
        tableCaption: "Beispielportfolios", columns: { name: "Portfolio", value: "Wert", weight: "Anteil" },
      },
    },
    howHeading: "So kommen Ihre Daten hinein",
    steps: [
      { title: "Broker wählen", text: "Trading 212, IBKR und eToro verbinden Sie mit einem API-Schlüssel. Bei den anderen laden Sie einen Export hoch, den Sie auf deren Website herunterladen.", image: "onboardingBrokers", alt: "Portfyl-Screenshot: Broker auswählen" },
      { title: "Vorschau prüfen", text: "Vor dem Speichern zeigen wir, was hinzugefügt wird, und markieren Trades, die Sie schon im Portfolio haben.", image: "importPreview", alt: "Portfyl-Screenshot: Importvorschau mit markierten Duplikaten" },
      { title: "Bestätigen", text: "Ihre Übersicht ist in wenigen Augenblicken fertig. Den Import können Sie innerhalb von 24 Stunden rückgängig machen.", image: null, alt: "" },
    ],
    factsHeading: "Was mit Ihren Daten passiert",
    dataFacts: [
      "Portfyl liest die Daten Ihres Brokers nur. Handeln oder Geld überweisen kann es nicht.",
      "Die Schlüssel zu Ihren Brokern speichern wir verschlüsselt.",
      "Ihr Portfolio sehen nur Sie. Konto und Daten können Sie jederzeit löschen.",
    ],
    pricing: {
      heading: "Preise", note: "Sie zahlen monatlich, die Preise enthalten die Mehrwertsteuer. Sie können jederzeit kündigen.",
      trial: "Neue Konten erhalten 10 Tage den Pro-Tarif gratis, ohne Zahlungskarte. Eine Testphase pro Person.", perMonth: "/ Monat",
      plans: [
        { name: "Free", features: ["1 Portfolio", "Unbegrenzt Positionen und Transaktionen", "3 Benachrichtigungen", "Import aus Dateien"] },
        { name: "Investor", features: ["5 Portfolios", "2 Broker-Anbindungen", "Vollständige Analysen", "Synchronisierung einmal täglich"] },
        { name: "Pro", features: ["15 Portfolios", "5 Broker-Anbindungen", "Eigene Vergleichsindizes", "Synchronisierung alle 6 Stunden"] },
      ],
    },
    faqHeading: "Häufige Fragen",
    questions: [
      {
        q: "Kann ich Portfyl schon jetzt ausprobieren?",
        a: "Ja. Bei jeder Funktion gibt es ein Beispiel mit erfundenen Daten, ein Konto brauchen Sie dafür nicht. Registrierungen gibt es vorerst nur auf Einladung.",
        aOpen: "Ja. Bei jeder Funktion gibt es ein Beispiel mit erfundenen Daten, ein Konto brauchen Sie dafür nicht. Ein eigenes Konto legen Sie kostenlos an. Neue Konten erhalten 10 Tage den Pro-Tarif gratis, ohne Zahlungskarte; es gibt eine Testphase pro Person, und sie wird zum Beispiel nicht gewährt, wenn dieselbe E-Mail-Adresse, dasselbe Netzwerk oder dasselbe Broker-Konto sie schon genutzt hat.",
      },
      { q: "Kann Portfyl für mich handeln?", a: "Nein. Portfyl liest die Daten Ihres Brokers nur und zeigt sie an. Kaufen und Verkaufen machen Sie weiterhin bei Ihrem Broker." },
      { q: "Was, wenn mein Broker nicht in der Liste steht?", a: "Sie können Ihre Transaktionen in einer eigenen CSV-Datei hochladen. Weitere Broker fügen wir laufend hinzu." },
      { q: "Ist Portfyl eine Anlageberatung?", a: "Nein. Portfyl zeigt Ihre eigenen Daten und öffentliche Unternehmenszahlen. Die Entscheidungen bleiben bei Ihnen." },
      { q: "Was passiert nach Ende der Testphase?", a: "Das Konto wechselt in den Free-Tarif. Ihre Daten bleiben erhalten, nur was über dem Free-Limit liegt, ist nur noch lesbar.", signupOnly: true },
    ],
    closing: "Sehen Sie sich an, wie ein Portfolio in Portfyl aussieht.",
    footer: { tagline: "Portfolio-Übersicht für Aktien und ETFs.", product: "Produkt", legal: "Rechtliches", contact: "Kontakt", examples: "Beispiele" },
    legal: [["terms", "Nutzungsbedingungen (EN)"], ["privacy", "Datenschutz (EN)"], ["security", "Sicherheit (EN)"]], legalLanguage: "en", legalNavigation: "Rechtliches",
  },
};
