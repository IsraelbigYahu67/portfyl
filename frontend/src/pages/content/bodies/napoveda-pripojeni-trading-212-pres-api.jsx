// Help article 1 (growth plan G2): connecting Trading 212 through the API key.
// Written from the real cloud flow: backend/routers/broker.py (connect, sync,
// auto-sync, disconnect), backend/t212_sync.py (history run states, needs_review),
// backend/plans.py (broker_sync, autosync_min_hours), backend/jobs.py (dead-letter
// state), frontend Settings.jsx, components/settings/T212ApiGuide.jsx and the Czech
// strings in i18n/messages/cs.js. When one of those changes, change this text and
// the lastmod in seo/pages/napoveda-pripojeni-trading-212-pres-api.js.
export default function Body() {
  return (
    <>
      <p>
        Trading 212 umí Portfylu předat data přes API. Portfyl je přes něj jen čte: stáhne vaše pozice, hotovost, nákupy,
        prodeje a dividendy. Nic neobchoduje. Klíč, který vytvoříte podle návodu níže, to ani nedovolí.
      </p>

      <h2>Co potřebujete</h2>
      <ul>
        <li>Účet Trading 212 a přístup do jeho nastavení.</li>
        <li>
          Plán Portfylu, který zahrnuje připojení brokera: Investor, Pro nebo aktivní zkušební období Pro. V bezplatném plánu
          se Trading 212 připojit nedá. Nahrajte místo toho soubor CSV, viz{" "}
          <a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a>.
        </li>
        <li>Jedno portfolio v Portfylu pro jeden účet Trading 212. Stejný účet nejde připojit ke dvěma portfoliím.</li>
      </ul>

      <h2>1. Vytvořte API klíč v Trading 212</h2>
      <ol>
        <li>V Trading 212 klepněte na tři vodorovné čárky (menu).</li>
        <li>Otevřete Nastavení.</li>
        <li>Zvolte API (Beta).</li>
        <li>Vygenerujte API klíč a zaškrtněte všechna oprávnění kromě dvou: Orders - Execute a Pies - Write.</li>
        <li>Zkopírujte API key ID a Secret key. Obě hodnoty budete potřebovat v dalším kroku.</li>
      </ol>
      <p>Zaškrtnout máte těchto osm oprávnění:</p>
      <ul>
        <li>Account data</li>
        <li>History - Dividends</li>
        <li>History - Orders</li>
        <li>History - Transactions</li>
        <li>Metadata</li>
        <li>Orders - Read</li>
        <li>Pies - Read</li>
        <li>Portfolio</li>
      </ul>
      <p>
        Dvě vynechaná oprávnění slouží k zadávání pokynů a k úpravě košů. Portfyl je nepotřebuje, proto je nechte vypnutá.
        Názvy oprávnění jsou tak, jak je ukazuje Trading 212, anglicky. Stejný návod najdete v Portfylu hned vedle polí pro
        klíč. Kdyby se menu v Trading 212 mezitím změnilo, hledejte v jeho nastavení položku API.
      </p>

      <h2>2. Vložte klíč do Portfylu</h2>
      <ol>
        <li>V Portfylu otevřete Nastavení → Připojení. Karta Trading 212 ukazuje stav Nepřipojeno.</li>
        <li>
          Vložte API key ID do prvního pole a Secret key do druhého. Ikona oka u prvního pole klíč ukáže, takže si můžete
          ověřit, že je celý.
        </li>
        <li>Klikněte na Připojit.</li>
      </ol>
      <p>
        Portfyl klíč nejdřív vyzkouší u Trading 212. Když projde, uvidíte zprávu „K Trading 212 se podařilo připojit“ a stav
        Připojeno. Klíč se uloží zašifrovaně. V nastavení se pak ukazuje jen jeho zkrácená podoba.
      </p>
      <p>Při připojení se mohou stát dvě věci:</p>
      <ul>
        <li>
          Portfyl smaže ukázková data, pokud jste si je při registraci vytvořili. Vaše skutečné transakce se tím nemažou.
        </li>
        <li>
          Pokud vybrané portfolio už obsahuje data od jiného brokera, Portfyl pro Trading 212 založí nové portfolio a přepne
          se do něj. Řekne vám to ve zprávě po připojení. Víc je v článku{" "}
          <a href="/napoveda/vice-portfolii/">Více portfolií v Portfylu</a>.
        </li>
      </ul>

      <h2>3. Spusťte první synchronizaci</h2>
      <p>
        V Nastavení → Připojení klikněte na Synchronizovat. V úvodním průvodci po registraci se první synchronizace spustí
        sama.
      </p>
      <p>Synchronizace má dvě části:</p>
      <ul>
        <li>
          Rychlá část stáhne aktuální pozice a zůstatek účtu. Potvrdí ji zpráva „Snímek aktualizován. Historie se dál načítá
          na pozadí.“
        </li>
        <li>
          Pomalá část stahuje historii pokynů, dividend a hotovostních transakcí. Běží na pozadí po stránkách, takže stránku
          můžete zavřít. Postup ukazuje řádek se stavem a s počtem dosud načtených pokynů, dividend a hotovostních transakcí.
        </li>
      </ul>
      <p>Než historie doběhne, ukazuje Dashboard hodnotu ze snímku Trading 212. Údaje o výkonnosti se doplní po dokončení importu.</p>
      <p>Stavy historie, které můžete vidět:</p>
      <table>
        <thead>
          <tr><th>Stav</th><th>Co znamená</th></tr>
        </thead>
        <tbody>
          <tr><td>Ve frontě</td><td>Import čeká, až na něj přijde řada.</td></tr>
          <tr><td>Stahujeme historii…</td><td>Portfyl načítá stránky historie z Trading 212.</td></tr>
          <tr><td>Čekáme na Trading 212…</td><td>Trading 212 omezil počet dotazů. Portfyl pokračuje sám v čase, který stav uvádí.</td></tr>
          <tr><td>Dokončujeme historii…</td><td>Stažená data se zapisují do portfolia.</td></tr>
          <tr><td>Historie importována</td><td>Hotovo. Historické analýzy jsou aktuální.</td></tr>
          <tr><td>Ke kontrole</td><td>Portfyl narazil na událost, kterou neumí zpracovat sám. Viz níže.</td></tr>
          <tr><td>Import se nezdařil</td><td>Spusťte novou synchronizaci tlačítkem Synchronizovat.</td></tr>
        </tbody>
      </table>

      <h2>Automatická synchronizace</h2>
      <p>
        Po připojení je automatická synchronizace vypnutá. Zapnete ji přepínačem Automatická synchronizace na kartě
        Trading 212. Kdy se má kontrola spouštět, nastavíte na kartě Plán automatické synchronizace, která je na stejné
        stránce. Zvolíte buď Denně v zadaný čas, nebo Každých N hodin, a uložíte tlačítkem Uložit plán. Plán platí pro celý
        pracovní prostor.
      </p>
      <p>
        Nejkratší interval určuje váš plán Portfylu. Investor kontroluje nejvýš jednou denně, Pro nejméně po šesti hodinách.
        Když zadáte kratší interval, použije se minimum plánu.
      </p>
      <p>
        Pokud automatická synchronizace několikrát za sebou selže, Portfyl ji vypne a u připojení ukáže „Připojení vyžaduje
        pozornost“ s důvodem. Po opravě přepínač zapněte znovu.
      </p>

      <h2>Když se něco nepovede</h2>
      <table>
        <thead>
          <tr><th>Co Portfyl ukáže</th><th>Co udělat</th></tr>
        </thead>
        <tbody>
          <tr>
            <td>Neplatný API klíč</td>
            <td>Zkontrolujte, že jste vložili API key ID i Secret key a že obě hodnoty jsou celé.</td>
          </tr>
          <tr>
            <td>API klíč nemá potřebná oprávnění</td>
            <td>Vytvořte nový klíč se všemi oprávněními ze seznamu výše, kromě Orders - Execute a Pies - Write.</td>
          </tr>
          <tr>
            <td>API klíč je neplatný nebo mu vypršela platnost</td>
            <td>Vytvořte v Trading 212 nový klíč a připojte ho znovu.</td>
          </tr>
          <tr>
            <td>Příliš mnoho požadavků</td>
            <td>Trading 212 omezuje počet dotazů. Počkejte minutu a zkuste to znovu.</td>
          </tr>
          <tr>
            <td>Tento API klíč je už připojený k jinému portfoliu</td>
            <td>Každé portfolio musí mít vlastní klíč. Použijte klíč jiného účtu, nebo ho nejdřív odpojte u původního portfolia.</td>
          </tr>
          <tr>
            <td>Tento účet Trading 212 je už přiřazen k jinému portfoliu, nebo toto portfolio patří jinému účtu</td>
            <td>Jeden účet patří vždy jednomu portfoliu. Pro druhý účet vytvořte nové portfolio.</td>
          </tr>
        </tbody>
      </table>

      <h3>Stav Ke kontrole</h3>
      <p>
        Trading 212 občas pošle v historii události, které Portfyl neumí bezpečně přijmout sám. Jde například o některé
        akciové splity, spin-offy nebo hotovostní transakce neznámého typu. Portfyl pak z historie nenaimportuje nic a ukáže
        seznam podezřelých událostí. Postup:
      </p>
      <ol>
        <li>Stáhněte z Trading 212 export CSV, který pokrývá historii alespoň do data uvedeného v hlášení.</li>
        <li>
          Nahrajte ho na stránce Import. Jak, popisuje článek{" "}
          <a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a>.
        </li>
        <li>Na kartě Trading 212 klikněte na Zkusit import historie znovu.</li>
      </ol>

      <h2>Odpojení</h2>
      <p>
        Tlačítko Odpojit smaže uložený klíč a uložený snímek pozic a zůstatku tohoto portfolia. Transakce, které už jsou
        naimportované, v portfoliu zůstanou. Chcete-li klíč zrušit úplně, smažte ho i v nastavení Trading 212.
      </p>

      <h2>Související články</h2>
      <ul>
        <li><a href="/napoveda/import-csv-nahled-a-vraceni/">Import CSV: náhled změn a vrácení do 24 hodin</a></li>
        <li><a href="/napoveda/vice-portfolii/">Více portfolií v Portfylu</a></li>
        <li><a href="/napoveda/jak-portfyl-pocita-dividendy/">Jak Portfyl počítá dividendy</a></li>
      </ul>
    </>
  );
}
