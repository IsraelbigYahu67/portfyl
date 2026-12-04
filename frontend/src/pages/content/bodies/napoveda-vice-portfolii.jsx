// Help article 6 (growth plan G2): several portfolios in one workspace. Written
// from backend/routers/portfolios.py (create, rename, delete), backend/plans.py
// (portfolio and broker-connection limits), backend/broker_sources.py, the frontend
// components/PortfolioSwitcher.jsx, hooks/useBrokerPortfolio.js, lib/brokerPortfolio.js,
// pages/Import.jsx, pages/Pricing.jsx, pages/Cash.jsx, pages/Transactions.jsx, the
// combined view (backend/tenancy.py require_portfolio_scope, spec
// docs/superpowers/specs/2026-12-01-portfyl-combined-portfolio-view-design.md) and the
// Czech strings in i18n/messages/cs.js.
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
        přepnete. Dashboard, Alokace, Dividendy, Analýza i Import pak ukazují vždy to vybrané. Máte-li alespoň dvě portfolia,
        nahoře v seznamu najdete i volbu Všechna portfolia, viz níže.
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

      <h2>Všechna portfolia: společný přehled</h2>
      <p>
        Volba Všechna portfolia v přepínači (nabídne se, když máte alespoň dvě portfolia) ukáže Dashboard, Alokaci,
        Transakce, Cash, Dividendy a Analýzu všech portfolií dohromady, jako jedno velké portfolio. Žádný plán na to není
        potřeba a Portfyl při tom nic nekopíruje: jen čte data, která už máte.
      </p>
      <ul>
        <li>
          <strong>Každé portfolio se nejdřív spočítá samo, potom se výsledky sečtou.</strong> Stejná akcie ve dvou
          portfoliích se na Dashboardu a v Alokaci ukáže jako jeden řádek: počet kusů se sečte a průměrná cena je vážená
          počtem kusů. Zisk je součet zisků obou portfolií.
        </li>
        <li>
          <strong>Prodej zůstává ve svém portfoliu.</strong> Prodej v jednom portfoliu nikdy nesníží počet kusů ani
          nákupní cenu v jiném, takže realizovaný zisk vychází z průměrné ceny právě toho portfolia, ne ze společného
          průměru.
        </li>
        <li>
          <strong>Výkonnost v procentech se váží penězi,</strong> ne průměrem procent. Portfolio o 100 000 s výnosem +10 %
          a portfolio o 10 000 s výnosem −20 % dají dohromady zhruba +7,3 %, ne −5 %.
        </li>
        <li>
          <strong>Dividendy</strong> se sčítají a každá se přepočte kurzem ke dni výplaty, stejně jako dosud.
        </li>
        <li>
          <strong>Transakce</strong> jsou jeden společný seznam se sloupcem Portfolio. Smazání řádku nebo poznámka k němu
          se vždy týká portfolia, do kterého řádek patří. Při přidání nové transakce se Portfyl nejdřív zeptá, do kterého
          portfolia patří.
        </li>
        <li>
          <strong>Cash</strong> ukazuje hotovost každého portfolia zvlášť a u každé částky říká, odkud je: „od brokera“
          (stav z Trading 212 přes API) nebo „dopočítané z pohybů“ (z importovaných a zadaných pohybů). Pod kartami je
          součet. Nový cash pohyb se vždy přidává do vybraného portfolia.
        </li>
      </ul>
      <p>
        Stránky, které vždy patří jednomu portfoliu (Import, připojení brokerů v Nastavení, upozornění a pozice na detailu
        akcie), ve společném přehledu ukážou jen krátké upozornění a tlačítka s názvy
        portfolií. Kliknutím na jedno z nich se do něj přepnete a stránka funguje jako obvykle. Nic se tak nikdy nezapíše
        do „výchozího“ portfolia bez vašeho vědomí.
      </p>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/pripojeni-trading-212-pres-api/">Jak připojit Trading 212 přes API klíč</a></li>
        <li><a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a></li>
      </ul>
    </>
  );
}
