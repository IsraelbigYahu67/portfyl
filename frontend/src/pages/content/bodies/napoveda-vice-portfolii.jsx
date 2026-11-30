// Help article 6 (growth plan G2): several portfolios in one workspace. Written
// from backend/routers/portfolios.py (create, rename, delete), backend/plans.py
// (portfolio and broker-connection limits), backend/broker_sources.py, the frontend
// components/PortfolioSwitcher.jsx, hooks/useBrokerPortfolio.js, lib/brokerPortfolio.js,
// pages/Import.jsx, pages/Pricing.jsx and the Czech strings in i18n/messages/cs.js.
// When one of those changes (notably the plan limits), change this text and the
// lastmod in seo/pages/napoveda-vice-portfolii.js.
export default function Body() {
  return (
    <>
      <p>
        Jeden účet v Portfylu (pracovní prostor) může obsahovat víc portfolií. Hodí se, když máte víc brokerů, víc účtů u
        jednoho brokera, nebo chcete oddělit třeba dlouhodobé investice od zkoušení. Data každého portfolia jsou oddělená:
        vlastní transakce, vlastní připojení k brokerovi, vlastní přehledy.
      </p>

      <h2>Přepnutí mezi portfolii</h2>
      <p>
        V levém menu (v telefonu v horní liště) je pole Portfolio s názvem právě otevřeného portfolia. Klikněte na něj a
        uvidíte seznam všech portfolií s počtem transakcí. Výchozí portfolio je označené. Kliknutím na jiné se do něj
        přepnete. Dashboard, Alokace, Dividendy, Analýza i Import pak ukazují vždy to vybrané.
      </p>

      <h2>Nové portfolio</h2>
      <ol>
        <li>Otevřete přepínač portfolií a klikněte na Nové portfolio.</li>
        <li>Zadejte název (nejvýš 64 znaků) a klikněte na Vytvořit.</li>
        <li>Portfyl se do nového portfolia rovnou přepne. Je prázdné: naimportujte do něj soubor nebo připojte brokera.</li>
      </ol>
      <p>Název musí být v pracovním prostoru jedinečný. Stejný název podruhé Portfyl odmítne.</p>

      <h2>Přejmenování a smazání</h2>
      <ul>
        <li>
          Přejmenovat portfolio můžete ikonou tužky u jeho názvu v přepínači. Ikony se na počítači objeví, když myší najedete
          na řádek.
        </li>
        <li>
          Smazat ho můžete ikonou koše. Portfyl se předtím zeptá („Smazat …?“) a upozorní, že se trvale odstraní všechny jeho
          transakce i případné připojení k brokerovi. Smazání nelze vrátit.
        </li>
        <li>Poslední zbývající portfolio smazat nejde. Pokud smažete výchozí portfolio, výchozím se stane nejstarší z ostatních.</li>
      </ul>

      <h2>Jeden broker, jedno portfolio</h2>
      <p>
        Portfyl se snaží, aby se data různých brokerů nemíchala. Když nahrajete soubor nebo připojíte brokera a vybrané
        portfolio už obsahuje data od jiného brokera (nebo ukázková či ručně zadaná data), Portfyl sám založí nové portfolio
        pojmenované podle brokera, například „Trading 212“. Přepne se do něj a v hlášení vám to oznámí. Kdyby takové jméno
        už existovalo, přidá číslo („Trading 212 2“).
      </p>
      <p>
        U importu souboru se v náhledu objeví tlačítko Raději importovat do (název původního portfolia), kterým rozhodnutí
        změníte. Pokud odejdete ze stránky, aniž byste import potvrdili, prázdné nové portfolio se zase smaže. Vlastní CSV ve
        formátu Portfylu do nového portfolia nikdy nepřesouvá.
      </p>

      <h2>Kolik portfolií můžete mít</h2>
      <p>Počet portfolií v pracovním prostoru určuje plán:</p>
      <table>
        <thead>
          <tr><th>Plán</th><th>Portfolií</th><th>Připojení k brokerům</th></tr>
        </thead>
        <tbody>
          <tr><td>Zdarma</td><td>1</td><td>Žádné (import souboru je zdarma)</td></tr>
          <tr><td>Investor</td><td>5</td><td>2</td></tr>
          <tr><td>Pro</td><td>15</td><td>5</td></tr>
        </tbody>
      </table>
      <p>
        Pokud limit dosáhnete, Portfyl nové portfolio nevytvoří. Při importu souboru to uvidíte v náhledu jako „Nové
        portfolio není k dispozici“ a import půjde do vybraného portfolia. Pozor: export z Trading 212 vždy nahrazuje celé
        portfolio. Pokud by šel do portfolia s jinými daty, v náhledu to uvidíte jako červené číslo Odstraněno, a můžete
        import zrušit. Případně ho do 24 hodin vrátíte, jak popisuje článek{" "}
        <a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a>.
      </p>

      <h2>Co Portfyl zatím nedělá</h2>
      <p>
        V aplikaci teď nenajdete společný přehled, který by sečetl všechna portfolia do jednoho čísla. Každé portfolio se
        prohlíží zvlášť.
      </p>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/pripojeni-trading-212-pres-api/">Jak připojit Trading 212 přes API klíč</a></li>
        <li><a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a></li>
      </ul>
    </>
  );
}
