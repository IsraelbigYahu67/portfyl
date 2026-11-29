// Help article 5 (growth plan G2): how currencies are converted. Written from
// backend/fx.py (fetch_fx_to_czk, bulk_fetch_fx, convert_amount),
// backend/routers/portfolio.py (_DisplayFx, _live_fx_to_czk, get_holdings,
// get_summary, _prepare_import_transactions, the T212 CSV normalisation),
// backend/routers/analytics.py (_lifetime_money_weighted), backend/currency_codes.py
// (GBX pence), frontend lib/displayCurrency.js, components/settings/PreferencesSettings.jsx,
// pages/Analytics.jsx, pages/Dividends.jsx and the Czech strings in i18n/messages/cs.js.
// When one of those changes, change this text and the lastmod in
// seo/pages/napoveda-jak-portfyl-prepocitava-meny.js.
export default function Body() {
  return (
    <>
      <p>
        Máte akcie v dolarech, eurech a třeba i v librách, ale chcete jedno číslo v korunách. Portfyl proto u každé
        transakce uloží kurz do koruny a přes korunu pak přepočítává do měny, kterou si zvolíte. Tento článek vysvětluje, kdy
        se používá kurz z doby nákupu a kdy dnešní kurz.
      </p>

      <h2>Zobrazovaná měna</h2>
      <p>
        Měnu, ve které Portfyl ukazuje částky, zvolíte v Nastavení → Preference → Zobrazovaná měna. Na výběr je USD, CZK,
        EUR, GBP a PLN. Volba se ukládá v tomto zařízení a při prvním spuštění se vybere podle jazyka aplikace (česky je to
        CZK). Pod volbou je vidět aktuální kurz, například „1 USD = … Kč“. Pokud se kurz nepodaří načíst, Portfyl napíše, že
        některé částky zůstávají v USD.
      </p>

      <h2>Kurz, který se uloží při zápisu transakce</h2>
      <p>
        Když se transakce zapíše do portfolia, Portfyl k ní uloží kurz její měny do koruny ke dni transakce:
      </p>
      <ul>
        <li>Při importu souboru a při synchronizaci s brokerem se kurz doplní automaticky.</li>
        <li>U ručně přidané transakce nebo hotovostního pohybu se kurz doplní při uložení.</li>
        <li>
          V exportu CSV z Trading 212 s účtem vedeným v Kč se použije kurz přímo ze souboru. Jinak se doplní denní kurz.
        </li>
      </ul>
      <p>
        Jako denní kurz se bere zavírací kurz dne od poskytovatele tržních dat. O víkendech a svátcích, kdy se kurz
        nestanovuje, se použije poslední známý kurz před tím dnem. Kdyby se kurz při zápisu nepodařilo zjistit, řádek bez
        kurzu se při zobrazení přepočítá dnešním kurzem.
      </p>

      <h2>Co se přepočítává kterým kurzem</h2>
      <table>
        <thead>
          <tr><th>Údaj</th><th>Kurz</th></tr>
        </thead>
        <tbody>
          <tr><td>Nákupní cena pozice</td><td>Kurz ke dni nákupu.</td></tr>
          <tr><td>Realizovaný zisk z prodeje</td><td>Prodejní cena kurzem ke dni prodeje, nákupní cena kurzem ke dni nákupu.</td></tr>
          <tr><td>Dividenda přijatá v jiné měně, než v jaké zobrazujete (součty zisku na Dashboardu a v seznamu pozic)</td><td>Kurz ke dni výplaty.</td></tr>
          <tr><td>Aktuální hodnota pozic</td><td>Dnešní kurz.</td></tr>
          <tr><td>Hotovost v různých měnách</td><td>Dnešní kurz.</td></tr>
        </tbody>
      </table>
      <p>
        Částka, která už je ve vaší zobrazované měně, se nepřepočítává vůbec. Americká akcie v pohledu v USD je tedy čistě v
        dolarech a kurz koruny na ni nemá vliv.
      </p>

      <h2>Proč se zisk v Kč a v USD liší</h2>
      <p>
        V pohledu v Kč je nákupní cena v korunách podle kurzu ke dni nákupu a aktuální hodnota v korunách podle dnešního
        kurzu. Zisk proto zahrnuje i změnu kurzu dolaru od nákupu. Když dolar od nákupu oslabil, bude zisk v Kč nižší než
        zisk v USD. Když posílil, bude vyšší. Víc o tom, jak to ovlivňuje srovnání s brokerem, je v článku{" "}
        <a href="/napoveda/proc-se-vynos-lisi-od-brokera/">Proč se výnos v Portfylu liší od čísla u brokera</a>.
      </p>

      <h2>Přehledy počítané přes dolar</h2>
      <p>
        Část přehledů se nejdřív spočítá v dolarech a do zvolené měny se převede dnešním kurzem. Jde o peněžní částky v bloku
        Celkově na stránce Analýza (Čistý zisk, Investovaný kapitál, Hodnota) a o karty přijatých a očekávaných dividend na
        Dashboardu a na stránce Dividendy. Částky i procenta (Prostý ROI, XIRR) se proto mohou od
        údajů na Dashboardu lišit o rozdíl kurzů. Dashboard a seznam pozic přepočítávají podle tabulky výše.
      </p>

      <h2>Libry a pence</h2>
      <p>
        Ceny akcií na Londýnské burze se často uvádějí v pencích (GBX), ne v librách. Portfyl s tím počítá: pence převádí kurzem
        libry vydělené stem.
      </p>

      <h2>Co kontrolovat, když částky nesedí</h2>
      <ol>
        <li>Je v Nastavení → Preference zvolená měna, ve které chcete částky číst?</li>
        <li>Porovnáváte částky ze stejného místa? Dashboard a Analýza se kvůli kurzům mohou lišit.</li>
        <li>
          Není u některé pozice upozornění na chybějící nebo zastaralou cenu? Takovou pozici Portfyl nemůže přesně ocenit.
        </li>
      </ol>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/proc-se-vynos-lisi-od-brokera/">Proč se výnos v Portfylu liší od čísla u brokera</a></li>
        <li><a href="/napoveda/jak-portfyl-pocita-dividendy/">Jak Portfyl počítá dividendy</a></li>
      </ul>
    </>
  );
}
