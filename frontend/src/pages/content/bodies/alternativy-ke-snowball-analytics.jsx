// Body of /alternativy-ke-snowball-analytics/ (see seo/pages/alternativy-ke-snowball-analytics.js).
// Competitor facts were re-read on official pages on 2026-12-14; the claim-by-claim review table is
// docs/seo/content-drafts/comparison-review-checklist.md. Portfyl facts come from backend/plans.py,
// backend/edition.py and the published Czech pages. Billing is off, so prices are worded as planned.
// Update the date in the text and `lastmod` only after a full re-read of the competitor pages.
export default function AlternativyKeSnowballAnalytics() {
  return (
    <>
      <p>
        Snowball Analytics je jeden z nejznámějších sledovačů portfolia. Proč hledat něco jiného? Nejčastěji kvůli
        jazyku (na stránkách Snowballu jsme češtinu mezi jazyky nenašli), kvůli limitu 10 pozic v bezplatném plánu nebo
        kvůli tomu, že napojení brokera je jen v placených plánech. Tento přehled srovnává pět nástrojů podle toho, co
        samy uvádějí na svých veřejných stránkách: Portfyl, Snowball Analytics, Sharesight, Parqet a getquin.
        {" "}<strong>Údaje jsou k 14. 12. 2026.</strong> Přehled nezahrnuje všechny dostupné nástroje a nezahrnutí
        neznamená hodnocení. <strong>Portfyl je naše vlastní služba</strong>, takže počítejte s naším úhlem pohledu.
        U každého nástroje píšeme, kdy se hodí spíš než ostatní.
      </p>

      <h2>Co si před výběrem ujasnit</h2>
      <ol>
        <li>
          <strong>U kterého brokera máte účet.</strong> Rozhodující je, jak se data dostanou dovnitř: automatické
          napojení, nebo soubor CSV.
        </li>
        <li>
          <strong>Jaký jazyk chcete.</strong> Většina zahraničních nástrojů nemá češtinu.
        </li>
        <li>
          <strong>Kolik pozic a portfolií potřebujete zdarma.</strong>
        </li>
        <li>
          <strong>Potřebujete daňové podklady?</strong> Žádný z nástrojů v přehledu nenabízí český daňový report, který
          bychom na jejich stránkách našli. Pokud ho potřebujete, hledejte nástroj přímo pro českou daň.
        </li>
        <li>
          <strong>Chcete aplikaci do telefonu?</strong>
        </li>
      </ol>

      <h2>Srovnání v tabulce</h2>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Portfyl</th>
            <th scope="col">Snowball Analytics</th>
            <th scope="col">Sharesight</th>
            <th scope="col">Parqet</th>
            <th scope="col">getquin</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Trading 212</th>
            <td>API (placené plány) a CSV</td>
            <td>CSV</td>
            <td>SnapTrade (denně) a CSV</td>
            <td>CSV</td>
            <td>Uvedeno v nápovědě, napojení přes API klíč</td>
          </tr>
          <tr>
            <th scope="row">Interactive Brokers</th>
            <td>Flex XML a API (placené plány)</td>
            <td>Automatická integrace (leden 2026), nápověda popisuje import reportů</td>
            <td>Automaticky 2× denně a Flex CSV</td>
            <td>Flex CSV; Autosync v beta, stránka Autosync uvádí „Soon“</td>
            <td>Uvedeno v nápovědě (automatické napojení nebo ruční zadání)</td>
          </tr>
          <tr>
            <th scope="row">XTB</th>
            <td>XLSX</td>
            <td>Report (Excel)</td>
            <td>CSV</td>
            <td>Nenašli jsme</td>
            <td>Mezi brokery v nápovědě jsme nenašli (jen import souboru nebo ruční zadání)</td>
          </tr>
          <tr>
            <th scope="row">DEGIRO</th>
            <td>CSV</td>
            <td>CSV podle nápovědy</td>
            <td>CSV a e-maily</td>
            <td>Rozporuplné údaje (PDF, CSV, Autosync v beta)</td>
            <td>Uvedeno v nápovědě (automatické napojení nebo ruční zadání)</td>
          </tr>
          <tr>
            <th scope="row">Bezplatný plán</th>
            <td>1 portfolio, neomezené pozice, bez napojení brokera</td>
            <td>1 portfolio, 10 pozic, bez napojení brokera</td>
            <td>1 portfolio, 10 pozic</td>
            <td>1 portfolio, 2 napojení</td>
            <td>Neomezená napojení bank a brokerů, ostatní limity jsme neověřili</td>
          </tr>
          <tr>
            <th scope="row">Placené plány od</th>
            <td>Investor, plánovaně 5,99 EUR/měs. (nezávazné)</td>
            <td>Starter 79,99 USD/rok</td>
            <td>Starter 7 EUR/měs. při ročním placení</td>
            <td>Plus 11,99 EUR/měs.</td>
            <td>Premium 89,99 EUR/rok</td>
          </tr>
          <tr>
            <th scope="row">Srovnání s indexem</th>
            <td>Graf zdarma, stránka Analýza v placených plánech</td>
            <td>Zdarma jen indexové fondy, libovolné aktivum od plánu Investor</td>
            <td>Od plánu Starter</td>
            <td>Od plánu Plus</td>
            <td>Podle dividendové stránky v plánu Premium</td>
          </tr>
          <tr>
            <th scope="row">Výnos</th>
            <td>TWR, IRR</td>
            <td>IRR, TWR (beta v květnu 2025)</td>
            <td>Peněžně vážený</td>
            <td>Výnos vážený kapitálem, TTWROR</td>
            <td>IRR a TTWROR</td>
          </tr>
          <tr>
            <th scope="row">Jazyk</th>
            <td>Čeština a 8 dalších</td>
            <td>Angličtina; od 30. 11. 2026 i němčina, portugalština a španělština</td>
            <td>Seznam jazyků jsme nenašli</td>
            <td>Web: DE, EN a další, čeština v seznamu není</td>
            <td>Web: EN, DE, ES, IT, PT</td>
          </tr>
          <tr>
            <th scope="row">Mobilní aplikace</th>
            <td>Webová aplikace, lze přidat na plochu</td>
            <td>Ano (podle jejich webu)</td>
            <td>Ano</td>
            <td>iOS a Android</td>
            <td>iOS a Android</td>
          </tr>
        </tbody>
      </table>
      <p>Ceny nejsou srovnatelné jedna ku jedné, protože plány mají jiné limity a funkce.</p>

      <h2>Portfyl</h2>
      <p>
        Portfyl je nový nástroj s českým rozhraním pro investory, kteří počítají v korunách. Ukazuje výkonnost
        portfolia, rozložení podle sektorů, typů aktiva a měn a dividendy. Trading 212 umí napojit přes API (jen čtení,
        placené plány) nebo importem CSV. Podporuje také Interactive Brokers, eToro, DEGIRO a XTB, u ostatních brokerů
        použijete vlastní CSV. Importy Interactive Brokers, DEGIRO a XTB jsou novější, proto si na skutečném exportu
        vždy zkontrolujte náhled. Bezplatný plán má neomezené pozice a transakce, ale jen jedno portfolio a bez
        napojení brokera.
      </p>
      <p>
        <strong>Hodí se spíš, pokud</strong> chcete česky, hodnotu v Kč a nepotřebujete široké automatické napojení.
        <strong> Méně se hodí, pokud</strong> potřebujete mnoho brokerů nebo nativní aplikaci z obchodu: Portfyl je
        webová aplikace. Výpočty Portfylu nejsou podkladem pro daňové přiznání. Portfyl je nový a v uzavřené betě.
      </p>
      <p>
        <strong>Cena:</strong> platby zatím nejsou zapnuté. Plánované ceny jsou 5,99 EUR (Investor) a 9,99 EUR (Pro)
        měsíčně včetně DPH, nejsou závazné a mohou se před spuštěním plateb změnit. Plánovaná zkušební doba je 10 dní
        Pro zdarma na vyzkoušení (1× na osobu, bez karty).
      </p>
      <p>
        Podrobnější srovnání: <a href="/porovnani-portfyl-vs-snowball-analytics/">Portfyl vs Snowball Analytics</a>.
      </p>

      <h2>Sharesight</h2>
      <p>
        Sharesight uvádí napojení na stovky brokerů a aplikací, přes 100 měn včetně CZK a časovou osu od roku 2006. Pro
        Trading 212 používá napojení přes SnapTrade s denním importem nákupů a prodejů. Zvládá Interactive Brokers,
        DEGIRO i XTB. Metodika je peněžně vážená. Plány Free (10 pozic), Starter 7 EUR, Standard 17 EUR a Premium
        23 EUR měsíčně při ročním placení, ceny v EUR včetně DPH. Má daňové reporty pro některé země, český report jsme
        nenašli.
      </p>
      <p>
        <strong>Hodí se spíš, pokud</strong> potřebujete široký výběr brokerů, hodně měn nebo nástroj s dlouhou
        historií. <strong>Méně se hodí, pokud</strong> chcete bezplatný plán nad 10 pozic nebo časově vážený výnos jako
        hlavní metriku. Seznam jazyků rozhraní jsme na jejich stránkách nenašli.
      </p>
      <p>
        Podrobně: <a href="/porovnani-portfyl-vs-sharesight/">Portfyl vs Sharesight</a>.
      </p>

      <h2>Parqet</h2>
      <p>
        Parqet je hamburský nástroj s aplikacemi pro iOS a Android a s analýzami jako X-Ray (rozložení skrz fondy ETF)
        a srovnání s libovolným benchmarkem. Uvádí přes 50 brokerů. Mezi automaticky napojenými jsou německé banky
        a brokeři, Trading 212 je přes CSV. Plány Basic zdarma, Plus 11,99 EUR a Investor 29,99 EUR měsíčně, u
        placených plánů 14 dní zdarma. Čeština v seznamu jazyků webové aplikace není.
      </p>
      <p>
        <strong>Hodí se spíš, pokud</strong> chcete mobilní aplikaci, pokročilé analýzy a nevadí vám němčina nebo
        angličtina. <strong>Méně se hodí, pokud</strong> hledáte češtinu nebo nižší cenu u placených plánů: Investor
        stojí v přehledu nejvíc.
      </p>
      <p>
        Podrobně: <a href="/porovnani-portfyl-vs-parqet/">Portfyl vs Parqet</a>.
      </p>

      <h2>getquin</h2>
      <p>
        getquin je berlínská aplikace, která kombinuje sledování portfolia s komunitou investorů. Uvádí přes půl milionu
        uživatelů, aplikace pro iOS a Android, servery v Německu a Evropě a bezplatný dividendový přehled. Na ceníku
        uvádí v plánu Free neomezená napojení bank a brokerů, Premium 89,99 EUR a Wealth 149,99 EUR ročně. Ceník píše,
        že ceny jsou bez daní, zatímco obchodní podmínky uvádějí ceny včetně DPH, proto cenu ověřte při objednávce.
        Nápověda getquin uvádí mezi brokery Trading 212, Interactive Brokers a DEGIRO (napojení přes Open Banking nebo
        ruční zadání; u Trading 212 přes klíč API). XTB ani eToro mezi nimi nejsou, ty by šly jen nahrát souborem
        (PDF, CSV nebo Excel) nebo zadat ručně. Open Banking funguje podle nich jen pro podporované brokery, ruční
        import pro všechny.
      </p>
      <p>
        <strong>Hodí se spíš, pokud</strong> chcete komunitu investorů a mobilní aplikaci. Češtinu na jejich webu jsme
        nenašli; web je podle jejich stránky anglicky, německy, španělsky, italsky a portugalsky.
      </p>

      <h2>Snowball Analytics</h2>
      <p>
        Pro úplnost: Snowball uvádí přes 1 000 automaticky napojitelných brokerů, IRR a TWR, rozložení včetně pohledu
        skrz fondy ETF a rebalancování. Bezplatný plán má 1 portfolio a 10 pozic a napojení brokera je jen
        v placených plánech. Rozhraní je anglické. <strong>Hodí se spíš, pokud</strong> potřebujete široké automatické
        napojení. Podrobnosti viz <a href="/porovnani-portfyl-vs-snowball-analytics/">srovnání Portfyl vs Snowball</a>.
      </p>

      <h2>Jak si vybrat</h2>
      <ul>
        <li>Máte jen Trading 212 a chcete česky: Portfyl nebo nástroj, kde stačí CSV.</li>
        <li>Máte účty u mnoha zahraničních brokerů: Snowball nebo Sharesight.</li>
        <li>Chcete aplikaci do telefonu a analýzu skrz ETF: Parqet nebo getquin.</li>
        <li>Hledáte komunitu: getquin.</li>
        <li>Potřebujete daně: žádný z těchto nástrojů, který bychom ověřili, nenabízí český daňový report.</li>
      </ul>
      <p>
        Před placením využijte zkušební dobu nebo bezplatný plán a vyzkoušejte import svého brokera na vlastních
        datech. Jak Portfyl počítá výnos, popisuje <a href="/metodika-vypoctu/">metodika výpočtů</a> a jak funguje
        import z Trading 212, stránka <a href="/sledovani-portfolia-trading-212/">sledování portfolia z
        Trading 212</a>.
      </p>

      <h2>Zdroje a co jsme neověřili</h2>
      <p>
        Všechny údaje o konkurentech jsou z jejich vlastních stránek, přečteno 14. 12. 2026. Stránky jsme četli
        nástrojem, který vrací text stránky, takže doslovné znění tabulek mohlo být zkráceno. Ceny, plány a funkce se
        mění; pokud najdete chybu, napište nám a opravíme ji. Zdroje u jednotlivých nástrojů jsou na stránkách
        srovnání ({" "}
        <a href="/porovnani-portfyl-vs-snowball-analytics/">Snowball</a>,
        {" "}<a href="/porovnani-portfyl-vs-sharesight/">Sharesight</a>,
        {" "}<a href="/porovnani-portfyl-vs-parqet/">Parqet</a>). U getquin jsme četli tyto stránky (14. 12. 2026):
      </p>
      <ul>
        <li>Ceník: getquin.com/pricing/ a obchodní podmínky getquin.com/general-terms-and-conditions/</li>
        <li>Import a aplikace: getquin.com/portfolio-tracker/ a nápověda help.getquin.com (kolekce „Portfolio Import“)</li>
        <li>Dividendy a výkonnost: getquin.com/dividend-tracker/ a getquin.com/portfolio-performance/</li>
        <li>Jazyky: getquin.com/portfolio-analysis/; servery: getquin.com/security/</li>
        <li>Společnost: getquin.com/about-us/ a getquin.com/imprint/</li>
      </ul>
      <p>
        <strong>Neověřili jsme:</strong> u getquin limity bezplatného plánu, délku zkušební doby, CZK, daňové reporty
        a jazyky samotné aplikace; u Snowballu měsíční ceny, seznam jazyků a měn a stav bety u TWR; u Sharesight jazyky
        rozhraní a CZK jako základní měnu; u Parqet XTB, údaje o DEGIRO a Autosync pro Interactive Brokers (stránky si
        odporují), DPH a CZK. Nástroje mimo přehled (včetně českých) nehodnotíme.
      </p>
    </>
  );
}
