// Help article 7 (growth plan G2): an unsupported broker, and how to ask for it.
// Written from the frontend components/onboarding/OnboardingView.jsx, pages/Onboarding.jsx,
// lib/onboardingBrokers.js (SUPPORTED_BROKERS, UNSUPPORTED_BROKERS), App.jsx (who sees
// the onboarding), api.js (requestBrokerSupport), backend/routers/broker_requests.py
// (limits), backend/routers/portfolio.py (_parse_native_row) and the Czech strings in
// i18n/messages/cs.js. It names no supported broker other than Trading 212 on purpose:
// the other importers run on synthetic fixtures and are not advertised yet (growth plan
// section 2). When one of those changes, change this text and the lastmod in
// seo/pages/napoveda-nepodporovany-broker.js.
export default function Body() {
  return (
    <>
      <p>
        Portfyl umí číst jen exporty a rozhraní brokerů, které zná. Pokud ten váš v seznamu není, není co zobrazit, protože
        data z něj se nedají načíst. Aplikace to říká hned na začátku, ještě než za cokoli zaplatíte. Tento článek ukazuje,
        jak zjistit, jestli je váš broker podporovaný, jak o něj požádat a co se dá dělat zatím.
      </p>

      <h2>Jak zjistit, jestli je broker podporovaný</h2>
      <p>Po registraci se úvodní průvodce ptá „Jakého brokera používáte?“. Postup:</p>
      <ol>
        <li>Do pole Hledat brokera napište jeho název.</li>
        <li>
          Podporovaní brokeři jsou v části Podporovaní. U každého je vidět, jak se do Portfylu dostanou data: API
          synchronizací, importem souboru, nebo obojím.
        </li>
        <li>
          Brokeři, které Portfyl zatím neumí, jsou v části Zatím nepodporovaní. Patří mezi ně například Revolut, Trade
          Republic, Freetrade nebo Robinhood. Kliknutím na název se dozvíte, že broker zatím není podporovaný.
        </li>
        <li>
          Pokud název v seznamu není, ukáže se „… v našem seznamu není“ a tlačítko Ověřit tohoto brokera. Klikněte na něj.
        </li>
      </ol>

      <h2>Jak požádat o podporu brokera</h2>
      <p>
        Na obrazovce „Portfyl zatím nepodporuje …“ je tlačítko Dejte mi vědět, až bude … podporován. Kliknutím odešlete
        název brokera a aplikace potvrdí, že se uložil. Pár pravidel:
      </p>
      <ul>
        <li>Název může mít nejvýš 60 znaků. Je to volný text, napište ho tak, jak se broker jmenuje.</li>
        <li>Tentýž název (na velikosti písmen nezáleží) se v jednom pracovním prostoru uloží jen jednou.</li>
        <li>Z jednoho pracovního prostoru se dá takto zadat nejvýš dvacet brokerů.</li>
        <li>Pokud se odeslání nepovede, aplikace to napíše a můžete to zkusit znovu.</li>
      </ul>
      <p>
        Tlačítko je jen v úvodním průvodci, který vidí nový účet bez portfolia. Pokud už portfolio máte, napište název
        brokera na <a href="mailto:support@portfyl.com">support@portfyl.com</a>. Čím víc lidí stejného brokera potřebuje, tím
        lépe se dá rozhodnout, co přidat.
      </p>

      <h2>Co můžete dělat mezitím</h2>
      <ul>
        <li>
          Prohlédnout si Portfyl s ukázkovými daty. V průvodci je to volba „Porozhlédnout se s ukázkovými daty (zdarma)“.
          Ukázková data jsou označená a po připojení skutečného účtu se odstraní.
        </li>
        <li>
          Začít s prázdným portfoliem a transakce zadávat ručně na stránce Transakce tlačítkem Přidat transakci.
        </li>
        <li>
          Naimportovat vlastní CSV. Stačí soubor se sloupci date, ticker, type, shares a price (a nepovinně currency a
          notes). Portfyl přijímá řádky typu buy, sell a dividend. Ukázku si stáhnete tlačítkem Stáhnout ukázku na stránce
          Import. Import je zdarma a nejdřív ukáže náhled. Podrobnosti jsou v článku{" "}
          <a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a>.
        </li>
      </ul>
      <p>
        U vlastního CSV myslete na dvě věci. Když sloupec currency vynecháte, použije se USD. A cena u dividendy je čistá
        dividenda na jeden kus, ne celková částka. Víc je v článku{" "}
        <a href="/napoveda/jak-portfyl-pocita-dividendy/">Jak Portfyl počítá dividendy</a>. Vlastní CSV neumí vklady,
        výběry ani poplatky, takže výsledek se může od brokera lišit víc než u podporovaných exportů.
      </p>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a></li>
        <li><a href="/napoveda/pripojeni-trading-212-pres-api/">Jak připojit Trading 212 přes API klíč</a></li>
      </ul>
    </>
  );
}
