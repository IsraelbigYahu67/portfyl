// Body of /porovnani-portfyl-vs-sharesight/ (see seo/pages/porovnani-portfyl-vs-sharesight.js).
// Competitor facts were re-read on official pages on 2026-12-14; the claim-by-claim review table is
// docs/seo/content-drafts/comparison-review-checklist.md. Portfyl facts come from backend/plans.py,
// backend/edition.py and the published Czech pages. Billing is off, so prices are worded as planned.
// Update the date in the text and `lastmod` only after a full re-read of the competitor pages.
export default function PorovnaniPortfylVsSharesight() {
  return (
    <>
      <p>
        Sharesight je dlouho zavedený sledovač portfolia z Nového Zélandu a Austrálie, který uvádí napojení na stovky
        brokerů a aplikací. Portfyl je menší nástroj zaměřený na výkonnost, rozložení a dividendy pro investory
        z Trading 212, Interactive Brokers, XTB a DEGIRO, s českým rozhraním. Obě služby tady srovnáváme podle toho, co
        samy uvádějí na svých veřejných stránkách. <strong>Údaje o Sharesight jsou k 14. 12. 2026.</strong>
        {" "}<strong>Portfyl je naše vlastní služba</strong>, takže počítejte s naším úhlem pohledu. Kde se hodí spíš
        Sharesight, píšeme to přímo.
      </p>

      <h2>Stručně</h2>
      <ul>
        <li>
          <strong>Sharesight se hodí spíš</strong>, pokud potřebujete širokou podporu brokerů, daňové reporty pro země,
          které je podporují, a nástroj s dlouhou historií.
        </li>
        <li>
          <strong>Portfyl se může hodit spíš</strong>, pokud chcete rozhraní česky, zobrazení hodnoty v korunách
          a bezplatný plán bez limitu 10 pozic.
        </li>
        <li>
          Metodika se liší: Sharesight počítá výnos jako peněžně vážený (varianta Modified Dietz), Portfyl ukazuje
          časově vážený růst (TWR) a roční IRR (XIRR).
        </li>
      </ul>

      <h2>Srovnání v tabulce</h2>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Portfyl</th>
            <th scope="col">Sharesight (k 14. 12. 2026)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Trading 212</th>
            <td>API klíč jen pro čtení (placené plány) a import CSV (všechny plány)</td>
            <td>
              Napojení přes SnapTrade s denním importem nákupů a prodejů (krátké prodeje nepodporuje); ruční nahrání
              CSV nebo e-mailů s výpisem
            </td>
          </tr>
          <tr>
            <th scope="row">Interactive Brokers</th>
            <td>Flex XML (všechny plány) a API synchronizace (placené plány)</td>
            <td>Nové obchody se přenášejí dvakrát denně, historie přes Flex Query CSV</td>
          </tr>
          <tr>
            <th scope="row">XTB</th>
            <td>Import XLSX</td>
            <td>Nahrání CSV</td>
          </tr>
          <tr>
            <th scope="row">DEGIRO</th>
            <td>Import CSV (Transactions a Account)</td>
            <td>Import CSV nebo e-maily s potvrzením obchodu</td>
          </tr>
          <tr>
            <th scope="row">Počet brokerů</th>
            <td>Trading 212, Interactive Brokers, eToro, DEGIRO, XTB a vlastní CSV</td>
            <td>
              „Stovky brokerů a finančních aplikací“ podle úvodní stránky; starší článek z roku 2023 uvádí přes 200
              brokerů
            </td>
          </tr>
          <tr>
            <th scope="row">Bezplatný plán</th>
            <td>1 portfolio, neomezené pozice a transakce</td>
            <td>1 portfolio, 10 pozic (včetně uzavřených)</td>
          </tr>
          <tr>
            <th scope="row">Placené plány</th>
            <td>Investor a Pro (plánované ceny viz níže)</td>
            <td>Starter, Standard, Premium (ceny níže)</td>
          </tr>
          <tr>
            <th scope="row">Srovnání s indexem</th>
            <td>Graf na přehledu ve všech plánech; stránka Analýza v placených plánech</td>
            <td>Od plánu Starter</td>
          </tr>
          <tr>
            <th scope="row">Metodika výnosu</th>
            <td>Růst v % jako TWR; roční IRR (XIRR) v placených plánech</td>
            <td>Peněžně vážený výnos (varianta Modified Dietz); TWR zmiňují jen jako jinou metodu</td>
          </tr>
          <tr>
            <th scope="row">Dividendy</th>
            <td>
              Přijaté dividendy po pozicích ve všech plánech; měsíční rozbor a odhad na 12 měsíců v placených plánech
            </td>
            <td>Sledování dividend z 700 000 cenných papírů, odhad až 3 roky dopředu (Future Income od plánu Standard)</td>
          </tr>
          <tr>
            <th scope="row">Měny</th>
            <td>Zobrazení v Kč, USD, EUR, GBP nebo PLN</td>
            <td>Přes 100 měn včetně CZK; CZK jako základní měnu portfolia jsme neověřili</td>
          </tr>
          <tr>
            <th scope="row">Daňové reporty</th>
            <td>Výpočty Portfylu nejsou podkladem pro daňové přiznání</td>
            <td>
              Součástí placených plánů; report kapitálových zisků jen pro portfolia s australským nebo kanadským
              daňovým rezidentstvím, český report jsme nenašli
            </td>
          </tr>
          <tr>
            <th scope="row">Export dat</th>
            <td>JSON celého pracovního prostoru nebo archiv souborů CSV</td>
            <td>Reporty do tabulky, PDF nebo na Google Drive</td>
          </tr>
          <tr>
            <th scope="row">Jazyk</th>
            <td>Aplikace v 9 jazycích včetně češtiny</td>
            <td>Seznam jazyků rozhraní jsme na jejich stránkách nenašli</td>
          </tr>
          <tr>
            <th scope="row">Aplikace</th>
            <td>Webová aplikace, kterou lze přidat na plochu telefonu</td>
            <td>Web a mobilní aplikace pro iOS a Android</td>
          </tr>
        </tbody>
      </table>

      <h2>Kdy se hodí spíš Sharesight</h2>
      <ul>
        <li>
          <strong>Šíře napojení.</strong> Sharesight uvádí stovky podporovaných brokerů a aplikací. Portfyl pokrývá pět
          brokerů a zbytek přes vlastní CSV.
        </li>
        <li>
          <strong>Daňové reporty.</strong> Sharesight je nabízí pro více zemí (například kapitálové zisky pro Austrálii
          a Kanadu). Český daňový report jsme u něj nenašli, takže pro české daňové přiznání nejspíš nebude řešením
          ani jeden z nás.
        </li>
        <li>
          <strong>Dividendová data.</strong> Sharesight uvádí dividendy ze 700 000 cenných papírů a odhad až tři roky
          dopředu.
        </li>
        <li>
          <strong>Historie a velikost.</strong> Podle stránky o společnosti uvádí přes 200 tisíc aktivních investorů
          a časovou osu od roku 2006.
        </li>
        <li>
          <strong>Měny.</strong> Sharesight podporuje přes 100 měn včetně CZK.
        </li>
      </ul>

      <h2>Kdy se může hodit spíš Portfyl</h2>
      <ul>
        <li>
          <strong>Čeština.</strong> Aplikace je česky a umí zobrazit hodnotu v Kč.
        </li>
        <li>
          <strong>Bezplatný plán.</strong> Free plán Portfylu neomezuje počet pozic a transakcí. Sharesight Free uvádí
          10 pozic včetně uzavřených, plán Starter 30.
        </li>
        <li>
          <strong>TWR.</strong> Sharesight na stránce o výpočtu uvádí peněžně vážený přístup. Portfyl ukazuje růst jako
          TWR a navíc roční IRR.
        </li>
        <li>
          <strong>Import bez klíče.</strong> CSV z Trading 212 stačí nahrát. Před uložením uvidíte náhled a import do
          24 hodin vrátíte.
        </li>
      </ul>

      <h2>Cena</h2>
      <p>
        Portfyl je v uzavřené betě a platby zatím nejsou zapnuté. Plánované ceny jsou 5,99 EUR (Investor) a 9,99 EUR
        (Pro) měsíčně včetně DPH, bez závazku a s možností změny před spuštěním plateb. Plánovaná zkušební doba je
        10 dní Pro zdarma na vyzkoušení (1× na osobu, bez karty).
      </p>
      <p>Sharesight uvádí na své evropské stránce ceny v EUR včetně DPH:</p>
      <table>
        <thead>
          <tr>
            <th scope="col">Plán</th>
            <th scope="col">Měsíčně při ročním placení</th>
            <th scope="col">Měsíčně při měsíčním placení</th>
            <th scope="col">Pozice</th>
            <th scope="col">Portfolia</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Free</th>
            <td>0</td>
            <td>0</td>
            <td>10</td>
            <td>1</td>
          </tr>
          <tr>
            <th scope="row">Starter</th>
            <td>7 EUR</td>
            <td>9,33 EUR</td>
            <td>30</td>
            <td>1</td>
          </tr>
          <tr>
            <th scope="row">Standard</th>
            <td>17 EUR</td>
            <td>22,67 EUR</td>
            <td>neomezeně</td>
            <td>4</td>
          </tr>
          <tr>
            <th scope="row">Premium</th>
            <td>23 EUR</td>
            <td>30,67 EUR</td>
            <td>neomezeně</td>
            <td>10</td>
          </tr>
        </tbody>
      </table>
      <p>
        Ceny nejsou srovnatelné jedna ku jedné, protože plány obsahují jiné funkce. Zkušební dobu Sharesight na stránce
        s cenami neuvádí (plán Free je trvalý). Pro srovnání: Portfyl Investor má až 5 portfolií a 2 napojení brokera
        a Pro 15 portfolií a 5 napojení.
      </p>

      <h2>Jak přejít</h2>
      <p>
        Doporučujeme nahrát data přímo od brokera, ne přes export ze Sharesight. U Trading 212 zvolte export historie
        (CSV) nebo klíč API, u Interactive Brokers Flex Query a u XTB a DEGIRO jejich exporty. Importy Interactive
        Brokers, DEGIRO a XTB jsou novější, proto si na skutečném exportu vždy zkontrolujte náhled před potvrzením.
        CSV z Trading 212 nahradí obsah portfolia, proto nahrávejte kompletní historii. Sharesight sám uvádí, že
        Trading 212 omezuje export na jedno roční období, takže historii je třeba nahrát po částech. Jestli lze export
        ze Sharesight nahrát do Portfylu bez úprav, jsme neověřili.
      </p>

      <h2>Co si ohlídat</h2>
      <p>
        Rozdíly ve výnosech mezi nástroji vznikají metodikou, kurzy a tím, jestli se započítají dividendy a poplatky.
        Srovnávejte stejné období a stejnou měnu. Jak Portfyl výnos počítá, popisuje
        {" "}<a href="/metodika-vypoctu/">metodika výpočtů</a>, rozdíl obou ukazatelů vysvětluje
        {" "}<a href="/twr-vs-xirr/">TWR vs XIRR</a>.
      </p>

      <h2>Zdroje a co jsme neověřili</h2>
      <p>
        Všechny údaje o Sharesight jsou z jejich vlastních stránek, přečteno 14. 12. 2026. Stránky jsme četli nástrojem,
        který vrací text stránky, takže doslovné znění tabulek mohlo být zkráceno. Ceny, plány a funkce konkurenta se
        mění; pokud najdete chybu, napište nám a opravíme ji.
      </p>
      <ul>
        <li>Ceny, limity a plány: sharesight.com/eu/pricing/ (14. 12. 2026)</li>
        <li>
          Brokeři: sharesight.com/partners/trading-212/, /interactive-brokers/, /degiro/, /xtb/ (14. 12. 2026)
        </li>
        <li>Počet brokerů: sharesight.com/eu/ a článek sharesight.com/blog/supported-brokers-global/ (z roku 2023)</li>
        <li>
          Nápověda: help.sharesight.com/benchmarking/, /performance_calculation_method/, /supported-fx-currencies/,
          /eu/capital_gains/, /exporting-a-report/ (14. 12. 2026)
        </li>
        <li>Dividendy: sharesight.com/dividend-tracker/ (14. 12. 2026)</li>
        <li>O společnosti: sharesight.com/about-us/ (14. 12. 2026)</li>
      </ul>
      <p>
        <strong>Neověřili jsme:</strong> zda lze vytvořit portfolio se základní měnou CZK, jazyky rozhraní Sharesight,
        zkušební dobu (na stránce s cenami není), český daňový report (na oficiálních stránkách jsme žádný nenašli)
        a aktuální přesný počet podporovaných brokerů.
      </p>

      <h2>Související</h2>
      <p>
        Širší přehled nástrojů je na stránce <a href="/alternativy-ke-snowball-analytics/">alternativy ke Snowball
        Analytics</a>. Další srovnání: <a href="/porovnani-portfyl-vs-snowball-analytics/">Portfyl vs Snowball
        Analytics</a> a <a href="/porovnani-portfyl-vs-parqet/">Portfyl vs Parqet</a>. Jak Portfyl pracuje
        s Trading 212, popisuje <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>.
      </p>
    </>
  );
}
