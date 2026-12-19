// Body of /porovnani-portfyl-vs-snowball-analytics/ (see seo/pages/porovnani-portfyl-vs-snowball-analytics.js).
// Competitor facts were re-read on official pages on 2026-12-14; the claim-by-claim review table is
// docs/seo/content-drafts/comparison-review-checklist.md. Portfyl facts come from backend/plans.py,
// backend/edition.py and the published Czech pages. Billing is off, so prices are worded as planned.
// Update the date in the text and `lastmod` only after a full re-read of the competitor pages.
export default function PorovnaniPortfylVsSnowballAnalytics() {
  return (
    <>
      <p>
        Snowball Analytics je zavedený sledovač portfolia s automatickým napojením na velký počet brokerů. Portfyl je
        menší nástroj zaměřený na výkonnost, rozložení a dividendy pro investory z Trading 212, Interactive Brokers,
        XTB a DEGIRO a celý je česky. Tato stránka je srovnává podle toho, co obě služby samy uvádějí na svých
        veřejných stránkách. <strong>Údaje o Snowball Analytics jsou k 14. 12. 2026</strong>, zdroje jsou na konci
        stránky. <strong>Portfyl je naše vlastní služba</strong>, takže berte srovnání s touto výhradou. Kde se hodí
        spíš Snowball, píšeme to přímo.
      </p>

      <h2>Stručně</h2>
      <ul>
        <li>
          <strong>Snowball se hodí spíš</strong>, pokud chcete automatické napojení na co nejvíc brokerů, potřebujete
          jednu aplikaci pro účty rozeseté po světě, chcete rebalancování nebo vám nevadí anglické rozhraní.
        </li>
        <li>
          <strong>Portfyl se může hodit spíš</strong>, pokud chcete rozhraní česky, zobrazení hodnoty v korunách a
          bezplatný plán bez limitu počtu pozic a transakcí a stačí vám nahrát export z brokera.
        </li>
        <li>
          Výpočty Portfylu nejsou podkladem pro daňové přiznání. Daňový report jsme na přečtených stránkách Snowballu
          nenašli, úplnost jejich nabídky jsme ale neověřovali. Potřebujete-li daňové podklady, ověřte si je u nástroje
          k tomu určeného.
        </li>
      </ul>

      <h2>Srovnání v tabulce</h2>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Portfyl</th>
            <th scope="col">Snowball Analytics (k 14. 12. 2026)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Trading 212</th>
            <td>Napojení přes API klíč jen pro čtení (placené plány) a import CSV (všechny plány)</td>
            <td>Import CSV; stránka nápovědy popisuje jen nahrání souboru</td>
          </tr>
          <tr>
            <th scope="row">Interactive Brokers</th>
            <td>Import Flex XML (všechny plány) a synchronizace přes API (placené plány)</td>
            <td>
              Seznam změn z 20. 1. 2026 uvádí nativní automatickou integraci; stránka nápovědy (naposledy upravená
              v roce 2024) popisuje ruční import reportu
            </td>
          </tr>
          <tr>
            <th scope="row">XTB</th>
            <td>Import XLSX</td>
            <td>Import reportu ve formátu Excel</td>
          </tr>
          <tr>
            <th scope="row">DEGIRO</th>
            <td>Import CSV (Transactions a Account)</td>
            <td>Stránka nápovědy popisuje ruční import CSV</td>
          </tr>
          <tr>
            <th scope="row">Ostatní brokeři</th>
            <td>Vlastní CSV (sloupce date, ticker, type, shares, price)</td>
            <td>
              Automatické napojení přes Plaid, Yodlee a SnapTrade, podle jejich webu přes 1 000 brokerů; import
              souborů od vybraných brokerů
            </td>
          </tr>
          <tr>
            <th scope="row">Bezplatný plán</th>
            <td>1 portfolio, neomezené pozice a transakce, import CSV, bez napojení brokera</td>
            <td>1 portfolio, 10 pozic, bez napojení brokera; dividendový kalendář je součástí</td>
          </tr>
          <tr>
            <th scope="row">Placené plány</th>
            <td>Investor a Pro (plánované ceny viz níže)</td>
            <td>Starter, Investor, Expert (ceny viz níže)</td>
          </tr>
          <tr>
            <th scope="row">Zkušební doba</th>
            <td>Plánovaně 10 dní Pro zdarma na vyzkoušení (1× na osobu, bez karty)</td>
            <td>14 dní bez karty u placených plánů (v době zkoušky lze přidat 2 portfolia)</td>
          </tr>
          <tr>
            <th scope="row">Srovnání s indexem</th>
            <td>
              Graf na přehledu ve všech plánech (S&amp;P 500, NASDAQ 100, STOXX 50); stránka Analýza v placených
              plánech
            </td>
            <td>V bezplatném plánu jen srovnání s indexovými fondy, libovolné aktivum od plánu Investor</td>
          </tr>
          <tr>
            <th scope="row">Metodika výnosu</th>
            <td>Růst v % jako časově vážený výnos (TWR); roční IRR (XIRR) v placených plánech</td>
            <td>
              IRR (XIRR) a TWR; seznam změn označil TWR v květnu 2025 jako beta, záznam o ukončení bety jsme
              nenašli
            </td>
          </tr>
          <tr>
            <th scope="row">Dividendy</th>
            <td>
              Dividendy po pozicích a nadcházející data ve všech plánech; měsíční rozbor a odhad na 12 měsíců
              v placených plánech
            </td>
            <td>Dividendový kalendář i v bezplatném plánu</td>
          </tr>
          <tr>
            <th scope="row">Měny</th>
            <td>Zobrazení v Kč, USD, EUR, GBP nebo PLN</td>
            <td>Více měn, základní měnu lze zvolit u portfolia; seznam měn ani CZK jsme na jejich stránkách nenašli</td>
          </tr>
          <tr>
            <th scope="row">Export dat</th>
            <td>Export celého pracovního prostoru ve formátu JSON nebo jako archiv souborů CSV</td>
            <td>Export pozic a transakcí do CSV ve všech plánech</td>
          </tr>
          <tr>
            <th scope="row">Jazyk</th>
            <td>Aplikace v 9 jazycích včetně češtiny</td>
            <td>
              Angličtina; seznam změn z 30. 11. 2026 přidává němčinu, brazilskou portugalštinu a španělštinu, češtinu
              jsme nenašli
            </td>
          </tr>
          <tr>
            <th scope="row">Aplikace</th>
            <td>Webová aplikace, kterou lze přidat na plochu telefonu</td>
            <td>Webová aplikace a mobilní aplikace (podle jejich webu od roku 2024)</td>
          </tr>
        </tbody>
      </table>

      <h2>Kdy se hodí spíš Snowball</h2>
      <p>
        Snowball uvádí automatické napojení přes poskytovatele Plaid, Yodlee a SnapTrade na „přes 1 000 brokerů“ z USA,
        Evropy, Británie a Asie. Portfyl má automatickou synchronizaci jen u Trading 212, Interactive Brokers a eToro
        a u ostatních brokerů používá soubory. Snowball také uvádí rebalancování a rozložení podle sektorů, odvětví,
        zemí a tříd aktiv včetně pohledu skrz fondy ETF. Portfyl rozložení podle sektorů, typů aktiv a měn ukazuje
        a rozklad podle zemí je jen na dashboardu v placených plánech. Snowball je také starší: podle stránky
        o společnosti vznikl v roce 2021 ve francouzském Lyonu a má mobilní aplikaci.
      </p>

      <h2>Kdy se může hodit spíš Portfyl</h2>
      <ul>
        <li>
          <strong>Čeština.</strong> Aplikace i stránky jsou česky. Na stránkách Snowballu jsme češtinu mezi jazyky
          nenašli.
        </li>
        <li>
          <strong>Koruny.</strong> Portfyl zobrazuje hodnotu v Kč a ukazuje měnovou expozici pro investora, který
          počítá v korunách.
        </li>
        <li>
          <strong>Bezplatný plán bez limitu pozic.</strong> Free plán Portfylu má neomezený počet pozic a transakcí
          (omezuje počet portfolií na jedno a napojení brokera). Free plán Snowballu má limit 10 pozic.
        </li>
        <li>
          <strong>Import bez klíče API.</strong> CSV z Trading 212 stačí nahrát, žádný klíč neposkytujete. Před
          uložením vidíte náhled a import lze do 24 hodin vrátit zpět.
        </li>
      </ul>

      <h2>Cena</h2>
      <p>
        Portfyl je v uzavřené betě a platby zatím nejsou zapnuté. Plánované ceny jsou 5,99 EUR (Investor) a 9,99 EUR
        (Pro) měsíčně včetně DPH, bez závazku a s možností změny před spuštěním plateb.
      </p>
      <p>
        Snowball uvádí ceny v USD a při ročním placení: Starter 79,99, Investor 149,99 a Expert 249,99 USD za rok.
        Stránka se o DPH nezmiňuje. Měsíční ceny se nám na stránce ceníku nepodařilo přečíst, proto je neuvádíme.
        Aktuální ceník najdete na <a href="https://snowball-analytics.com/pricing" rel="noopener">snowball-analytics.com/pricing</a>.
        Plány mají jiné limity a funkce, takže ceny nejsou srovnatelné jedna ku jedné.
      </p>

      <h2>Jak přejít</h2>
      <p>
        Nejčistší cesta není exportovat ze Snowballu, ale nahrát data přímo od brokera. U Trading 212 zvolíte export
        historie (CSV) nebo klíč API, u Interactive Brokers Flex Query a u XTB a DEGIRO jejich exporty. Importy
        Interactive Brokers, DEGIRO a XTB jsou novější, proto si na skutečném exportu vždy zkontrolujte náhled před
        potvrzením. Portfyl před uložením ukáže, kolik řádků přibude a kolik se odebere. CSV z Trading 212 nahradí
        obsah portfolia, a proto nahrávejte kompletní historii. Soubor Portfyl odmítne celý, pokud obsahuje akci, kterou
        neumí přečíst, a vaše data zůstanou beze změny. Jestli lze exportní soubor Snowballu nahrát do Portfylu bez
        úprav, jsme neověřili.
      </p>

      <h2>Co si ohlídat</h2>
      <p>
        Oba nástroje počítají z dat, která jim dodáte, a ceny berou z veřejných zdrojů. Rozdíl ve výnosech mezi nástroji
        může vzniknout metodikou (TWR, IRR), kurzy a tím, zda se započítají dividendy. Srovnávejte proto stejné období
        a stejnou měnu. Jak Portfyl výnos počítá, popisuje stránka <a href="/metodika-vypoctu/">metodika výpočtů</a>
        {" "}a rozdíl obou ukazatelů vysvětluje <a href="/twr-vs-xirr/">TWR vs XIRR</a>.
      </p>

      <h2>Zdroje a co jsme neověřili</h2>
      <p>
        Všechny údaje o Snowball Analytics jsou z jejich vlastních stránek, přečteno 14. 12. 2026. Stránky jsme četli
        nástrojem, který vrací text stránky, takže doslovné znění tabulek mohlo být zkráceno. Ceny, plány a funkce
        konkurenta se mění; pokud najdete chybu, napište nám a opravíme ji.
      </p>
      <ul>
        <li>Ceník, plány, limity a zkušební doba: snowball-analytics.com/pricing (14. 12. 2026)</li>
        <li>Trading 212, Interactive Brokers, DEGIRO, XTB: help.snowball-analytics.com/import-trading212/, /import-ibkr/, /import-degiro/, /import-xtb/ (14. 12. 2026)</li>
        <li>Seznam změn (IBKR integrace, XTB, TWR beta, jazyky): help.snowball-analytics.com/changelog/ (14. 12. 2026)</li>
        <li>Napojení přes Plaid, Yodlee a SnapTrade, rozložení a rebalancování: snowball-analytics.com a /portfolio-tracker (14. 12. 2026)</li>
        <li>Výnos IRR a TWR: help.snowball-analytics.com/xirr/ a /twr-time-weighted-rate-of-return/ (14. 12. 2026)</li>
        <li>O společnosti: snowball-analytics.com/about (14. 12. 2026)</li>
      </ul>
      <p>
        <strong>Neověřili jsme:</strong> měsíční ceny Snowballu a zda zahrnují DPH, kompletní seznam jejich jazyků
        a měn (včetně CZK), jestli má Snowball daňové reporty (na přečtených stránkách jsme žádný nenašli), jestli
        TWR už není ve fázi beta a kompatibilitu exportu Snowballu s importem Portfylu. U Interactive Brokers si
        seznam změn a stránka nápovědy odporují, proto uvádíme obojí.
      </p>

      <h2>Související</h2>
      <p>
        Širší přehled nástrojů je na stránce <a href="/alternativy-ke-snowball-analytics/">alternativy ke Snowball
        Analytics</a>. Další srovnání: <a href="/porovnani-portfyl-vs-sharesight/">Portfyl vs Sharesight</a> a
        {" "}<a href="/porovnani-portfyl-vs-parqet/">Portfyl vs Parqet</a>. Jak Portfyl pracuje s Trading 212,
        popisuje stránka <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>.
      </p>
    </>
  );
}
