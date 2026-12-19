// Body of /porovnani-portfyl-vs-parqet/ (see seo/pages/porovnani-portfyl-vs-parqet.js).
// Competitor facts were re-read on official pages on 2026-12-14; the claim-by-claim review table is
// docs/seo/content-drafts/comparison-review-checklist.md. Portfyl facts come from backend/plans.py,
// backend/edition.py and the published Czech pages. Billing is off, so prices are worded as planned.
// Update the date in the text and `lastmod` only after a full re-read of the competitor pages.
export default function PorovnaniPortfylVsParqet() {
  return (
    <>
      <p>
        Parqet je hamburský sledovač portfolia s aplikacemi pro iOS a Android a velkou uživatelskou základnou
        v německy mluvících zemích. Portfyl je menší nástroj s českým rozhraním, zaměřený na výkonnost, rozložení
        a dividendy pro investory z Trading 212, Interactive Brokers, XTB a DEGIRO. Tady je srovnáváme podle toho, co
        obě služby samy uvádějí na veřejných stránkách. <strong>Údaje o Parqet jsou k 14. 12. 2026.</strong>
        {" "}<strong>Portfyl je naše vlastní služba</strong>, takže počítejte s naším úhlem pohledu. Kde se hodí spíš
        Parqet, píšeme to přímo.
      </p>

      <h2>Stručně</h2>
      <ul>
        <li>
          <strong>Parqet se hodí spíš</strong>, pokud chcete nativní mobilní aplikaci, automatické napojení na německé
          brokery (Trade Republic, Scalable Capital, ING a další) a pokročilé analýzy včetně X-Ray (pohled skrz fondy
          ETF).
        </li>
        <li>
          <strong>Portfyl se může hodit spíš</strong>, pokud chcete rozhraní česky, zobrazení hodnoty v korunách
          a bezplatný plán, ve kterém je srovnání s indexem na grafu přehledu.
        </li>
        <li>Pro Trading 212 vám oba nástroje nabídnou import CSV. Portfyl navíc umí napojení přes API.</li>
      </ul>

      <h2>Srovnání v tabulce</h2>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Portfyl</th>
            <th scope="col">Parqet (k 14. 12. 2026)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Trading 212</th>
            <td>API klíč jen pro čtení (placené plány) a import CSV (všechny plány)</td>
            <td>Import souboru CSV</td>
          </tr>
          <tr>
            <th scope="row">Interactive Brokers</th>
            <td>Flex XML (všechny plány) a API synchronizace (placené plány)</td>
            <td>
              Import Flex Query CSV. Automatická synchronizace (Autosync): seznam změn z 2. 10. 2026 ji uvádí jako
              beta, stránka Autosync ji stále označuje „Soon“
            </td>
          </tr>
          <tr>
            <th scope="row">XTB</th>
            <td>Import XLSX</td>
            <td>XTB jsme na oficiálních stránkách Parqet nenašli</td>
          </tr>
          <tr>
            <th scope="row">DEGIRO</th>
            <td>Import CSV (Transactions a Account)</td>
            <td>
              Stránky si odporují: nápověda z 23. 10. 2026 uvádí import PDF a CSV nerozpozná, seznam změn uvádí
              import CSV včetně českých exportů (29. 5. 2026) a Autosync v beta (6. 11. 2026)
            </td>
          </tr>
          <tr>
            <th scope="row">Počet brokerů</th>
            <td>Trading 212, Interactive Brokers, eToro, DEGIRO, XTB a vlastní CSV</td>
            <td>„Přes 50“ přes import nebo Autosync</td>
          </tr>
          <tr>
            <th scope="row">Bezplatný plán</th>
            <td>1 portfolio, neomezené pozice a transakce</td>
            <td>Basic: 1 portfolio, 2 napojení, neomezené cenné papíry, 5 ostatních aktiv</td>
          </tr>
          <tr>
            <th scope="row">Placené plány</th>
            <td>Investor a Pro (plánované ceny viz níže)</td>
            <td>Plus a Investor (ceny níže)</td>
          </tr>
          <tr>
            <th scope="row">Zkušební doba</th>
            <td>Plánovaně 10 dní Pro zdarma na vyzkoušení (1× na osobu, bez karty)</td>
            <td>14 dní zdarma u plánů Plus a Investor</td>
          </tr>
          <tr>
            <th scope="row">Srovnání s indexem</th>
            <td>Graf na přehledu ve všech plánech; stránka Analýza v placených plánech</td>
            <td>
              Srovnání výkonnosti od plánu Plus; benchmarkem může být index, ETF, akcie, zlato, kryptoměna i vlastní
              portfolio
            </td>
          </tr>
          <tr>
            <th scope="row">Metodika výnosu</th>
            <td>Růst v % jako TWR; roční IRR (XIRR) v placených plánech</td>
            <td>
              Výnos vážený kapitálem a časově vážený výnos (TTWROR); graf TTWROR od plánu Plus, TTWROR u portfolia
              a pozic je podle nápovědy vidět i v plánu Basic
            </td>
          </tr>
          <tr>
            <th scope="row">Dividendy</th>
            <td>
              Přijaté dividendy po pozicích ve všech plánech; měsíční rozbor a odhad na 12 měsíců v placených plánech
            </td>
            <td>
              Dividendový kalendář: Basic oznámené dividendy na 3 měsíce, Plus a Investor i očekávané do konce
              příštího roku
            </td>
          </tr>
          <tr>
            <th scope="row">Rozložení</th>
            <td>Pozice, sektory, typ aktiva a měny ve všech plánech; země v placených plánech na dashboardu</td>
            <td>X-Ray (země a sektory skrz fondy ETF) od plánu Plus</td>
          </tr>
          <tr>
            <th scope="row">Měny</th>
            <td>Zobrazení v Kč, USD, EUR, GBP nebo PLN</td>
            <td>„40+“ měn podle ceníku; CZK jsme na jejich stránkách nenašli</td>
          </tr>
          <tr>
            <th scope="row">Daně</th>
            <td>Výpočty Portfylu nejsou podkladem pro daňové přiznání</td>
            <td>Přehled zaplacené srážkové daně po letech a zemích (Plus a Investor); český report jsme nenašli</td>
          </tr>
          <tr>
            <th scope="row">Export dat</th>
            <td>JSON celého pracovního prostoru nebo archiv souborů CSV</td>
            <td>Export aktivit do CSV; podle článku z roku 2022 pro Plus a Investor, novější zdroj jsme nenašli</td>
          </tr>
          <tr>
            <th scope="row">Jazyk</th>
            <td>Aplikace v 9 jazycích včetně češtiny</td>
            <td>
              Web: němčina, angličtina, dánština, španělština, francouzština, italština, polština, portugalština;
              čeština v seznamu není
            </td>
          </tr>
          <tr>
            <th scope="row">Mobilní aplikace</th>
            <td>Webová aplikace, kterou lze přidat na plochu telefonu</td>
            <td>Aplikace pro iOS a Android</td>
          </tr>
        </tbody>
      </table>

      <h2>Kdy se hodí spíš Parqet</h2>
      <ul>
        <li>
          <strong>Mobilní aplikace.</strong> Parqet má aplikace pro iOS a Android.
        </li>
        <li>
          <strong>Autosync německých brokerů.</strong> Trade Republic, Scalable Capital, ING, comdirect, Consorsbank
          a finanzen.net ZERO jsou podle jejich stránky dostupné všem uživatelům (u části jen v mobilní aplikaci).
        </li>
        <li>
          <strong>Analýza.</strong> X-Ray, srovnání s libovolným benchmarkem včetně vlastního portfolia, TTWROR
          a dividendová data k více než 35 000 akcií a fondů ETF.
        </li>
        <li>
          <strong>Velikost.</strong> Parqet uvádí přes 400 000 uživatelů a přes 18 miliard EUR sledovaných aktiv.
        </li>
        <li>
          <strong>Aktivní vývoj importů.</strong> Seznam změn Parqet uvádí v roce 2026 řadu úprav importu, například
          podporu českých exportů z DEGIRO (květen 2026).
        </li>
      </ul>

      <h2>Kdy se může hodit spíš Portfyl</h2>
      <ul>
        <li>
          <strong>Čeština v rozhraní a koruny.</strong> Aplikace je česky. V seznamu jazyků Parqet jsme češtinu
          nenašli.
        </li>
        <li>
          <strong>Srovnání s indexem v bezplatném plánu.</strong> Křivky S&amp;P 500, NASDAQ 100 a STOXX 50 jsou na
          grafu přehledu ve všech plánech. Podrobnější srovnání na stránce Analýza je od plánu Investor.
        </li>
        <li>
          <strong>Bezplatný plán bez limitu pozic a transakcí.</strong> Free plán Portfylu neomezuje počet pozic ani
          transakcí, ale nepropojuje brokera.
        </li>
        <li>
          <strong>Napojení Trading 212 přes API</strong> v placených plánech.
        </li>
      </ul>

      <h2>Cena</h2>
      <p>
        Portfyl je v uzavřené betě a platby zatím nejsou zapnuté. Plánované ceny jsou 5,99 EUR (Investor) a 9,99 EUR
        (Pro) měsíčně včetně DPH, bez závazku a s možností změny před spuštěním plateb. Plánovaná zkušební doba je
        10 dní Pro zdarma na vyzkoušení (1× na osobu, bez karty).
      </p>
      <p>
        Parqet uvádí ceny v EUR: Basic zdarma, <strong>Plus 11,99 EUR měsíčně</strong> (5 portfolií, 5 napojení)
        a <strong>Investor 29,99 EUR měsíčně</strong> (20 portfolií, 20 napojení). U plánů Plus a Investor je prvních
        14 dní zdarma a při ročním placení Parqet uvádí slevu („3 měsíce zdarma“ u Plus, „1 měsíc zdarma“ u Investor).
        Zda ceny zahrnují DPH, stránka neříká. Plány nejsou stejné, proto nejde o srovnání jedna ku jedné. Pro srovnání:
        Portfyl Investor má až 5 portfolií a 2 napojení brokera, Pro 15 portfolií a 5 napojení.
      </p>

      <h2>Jak přejít</h2>
      <p>
        Doporučujeme nahrát data přímo od brokera. U Trading 212 zvolte export historie (CSV) nebo klíč API, u
        Interactive Brokers Flex Query, u XTB a DEGIRO jejich exporty. Importy Interactive Brokers, DEGIRO a XTB jsou
        novější, proto si na skutečném exportu vždy zkontrolujte náhled před potvrzením. Portfyl před uložením ukáže
        náhled změn. CSV z Trading 212 nahradí obsah portfolia, proto nahrávejte kompletní historii. Jestli lze CSV
        export z Parqet nahrát do Portfylu bez úprav, jsme neověřili.
      </p>

      <h2>Co si ohlídat</h2>
      <p>
        Číslo výnosu se mezi nástroji liší metodikou. Parqet rozlišuje výnos vážený kapitálem a TTWROR, Portfyl ukazuje
        TWR a roční IRR. Srovnávejte stejné období a měnu. Jak Portfyl výnos počítá, popisuje
        {" "}<a href="/metodika-vypoctu/">metodika výpočtů</a> a rozdíl obou ukazatelů vysvětluje
        {" "}<a href="/twr-vs-xirr/">TWR vs XIRR</a>.
      </p>

      <h2>Zdroje a co jsme neověřili</h2>
      <p>
        Všechny údaje o Parqet jsou z jejich vlastních stránek, přečteno 14. 12. 2026. Stránky jsme četli nástrojem,
        který vrací text stránky, takže doslovné znění tabulek mohlo být zkráceno. Ceny, plány a funkce konkurenta se
        mění; pokud najdete chybu, napište nám a opravíme ji.
      </p>
      <ul>
        <li>Ceny, limity plánů, zkušební doba: parqet.com/en/pricing (14. 12. 2026)</li>
        <li>Počet brokerů a velikost: parqet.com/en/press (údaje z října 2026) a parqet.com/en/autosync</li>
        <li>Autosync, seznam změn: parqet.com/en/autosync, parqet.com/en/changelog (14. 12. 2026)</li>
        <li>
          Trading 212, DEGIRO, Interactive Brokers: faq.parqet.com/en/articles/765626-trading-212-csv-import,
          /871912-degiro-pdf-import, /651188-interactive-brokers-captrader-lynx-csv-import
        </li>
        <li>
          Srovnání výkonnosti, TTWROR, X-Ray, dividendový kalendář: parqet.com/en/performance-comparison,
          faq.parqet.com/en/articles/650587-return-vs-ttwror, parqet.com/en/x-ray,
          faq.parqet.com/en/articles/870896-dividend-calendar-see-upcoming-dividends-and-sync-them-with-your-calendar
        </li>
        <li>Jazyky: faq.parqet.com/de/articles/650610-wie-kann-ich-die-sprache-andern</li>
        <li>Aplikace: parqet.com/en/app; daňový přehled: parqet.com/en/blog/tax-dashboard (2024); export: parqet.com/en/blog/export (2022)</li>
      </ul>
      <p>
        <strong>Neověřili jsme:</strong> XTB u Parqet, který údaj o DEGIRO a Autosync pro Interactive Brokers je
        aktuální (oficiální stránky si odporují), zda ceny zahrnují DPH, roční ceny v číslech, zda lze zvolit CZK jako
        měnu portfolia, český daňový report a aktuální podmínky exportu CSV (jediný zdroj je článek z roku 2022).
      </p>

      <h2>Související</h2>
      <p>
        Širší přehled nástrojů je na stránce <a href="/alternativy-ke-snowball-analytics/">alternativy ke Snowball
        Analytics</a>. Další srovnání: <a href="/porovnani-portfyl-vs-snowball-analytics/">Portfyl vs Snowball
        Analytics</a> a <a href="/porovnani-portfyl-vs-sharesight/">Portfyl vs Sharesight</a>. Jak výnos porovnat
        s indexem, popisuje <a href="/porovnani-portfolia-s-indexem/">porovnání portfolia s indexem</a>, dividendy
        řeší <a href="/sledovani-dividend/">sledování dividend</a>.
      </p>
    </>
  );
}
