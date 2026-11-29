// Body of /sledovani-portfolia-trading-212/ (see seo/pages/sledovani-portfolia-trading-212.js).
// Every claim here was checked against the cloud edition code on 2026-11-28
// (draft: docs/seo/content-drafts/sledovani-portfolia-trading-212.md). The
// layout owns the h1, the "updated" line, the advice note and the call to action.
export default function SledovaniPortfoliaTrading212() {
  return (
    <>
      <p>
        Portfyl načte obchody, dividendy a hotovost z vašeho účtu Trading 212 a spočítá z nich výkonnost, rozložení a
        dividendy celého portfolia. Data se dají dostat dovnitř dvěma způsoby: napojením přes API, nebo nahráním
        exportu ve formátu CSV. Tato stránka popisuje, co z účtu uvidíte, jak oba způsoby fungují a kde mají limity.
      </p>

      <h2>Co z Trading 212 v Portfylu uvidíte</h2>
      <ul>
        <li>
          <strong>Pozice.</strong> U každé pozice její váhu a hodnotu. Hned poznáte, jestli vám jedna akcie nebo jeden
          sektor netvoří příliš velkou část portfolia.
        </li>
        <li>
          <strong>Výkonnost.</strong> Vývoj hodnoty portfolia a jeho růst v procentech za zvolené období. Svůj výsledek
          můžete porovnat s indexy S&amp;P 500, NASDAQ 100 nebo STOXX 50. Jak to funguje, popisuje
          článek <a href="/vykonnost-portfolia-vs-benchmark/">výkonnost portfolia a srovnání s indexem</a>.
        </li>
        <li>
          <strong>Rozložení.</strong> Portfolio podle pozic, sektorů a měn. Více
          v článku <a href="/rozlozeni-portfolia/">rozložení portfolia podle sektorů a měn</a>.
        </li>
        <li>
          <strong>Dividendy.</strong> Přijaté dividendy za aktuální rok po měsících a podle firem, celková částka od
          začátku sledování a odhad plateb na dalších dvanáct měsíců. Odhad vychází z historie výplat, není to slib, že
          firma dividendu skutečně vyplatí. Tento rozbor dividend je součástí placených plánů. Podrobnosti najdete
          v článku <a href="/sledovani-dividend/">sledování dividend po měsících</a>.
        </li>
        <li>
          <strong>Hotovost.</strong> Pokud ji Portfyl z vašich dat zná, ukáže se jako samostatná položka (Cash)
          v rozložení portfolia.
        </li>
      </ul>
      <p>
        Hodnoty se přepočítají do měny, kterou si zvolíte, a účty u různých brokerů můžete mít vedle sebe jako
        samostatná portfolia. Portfyl počítá výkonnost, rozložení a dividendy. Daň z příjmu ani podklady pro daňové
        přiznání nepřipravuje.
      </p>

      <h2>Dva způsoby, jak data nahrát</h2>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Napojení přes API</th>
            <th scope="col">Import souboru CSV</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Co potřebujete</th>
            <td>Klíč API s oprávněními jen pro čtení</td>
            <td>Export historie z Trading 212, žádný klíč</td>
          </tr>
          <tr>
            <th scope="row">Aktualizace</th>
            <td>Ruční nebo automatická synchronizace</td>
            <td>Export nahráváte znovu sami</td>
          </tr>
          <tr>
            <th scope="row">Dostupnost</th>
            <td>Jen v placených plánech</td>
            <td>Ve všech plánech</td>
          </tr>
        </tbody>
      </table>
      <p>
        Co je v kterém plánu, najdete v ceníku na <a href="/">úvodní stránce</a>.
      </p>

      <h3>1. Napojení přes API (jen čtení)</h3>
      <p>Portfyl se k Trading 212 připojí klíčem API, který si vytvoříte přímo u brokera:</p>
      <ol>
        <li>V aplikaci Trading 212 otevřete menu (tři vodorovné čárky) a zvolte <strong>Settings</strong>.</li>
        <li>Vyberte <strong>API (Beta)</strong>.</li>
        <li>
          Vygenerujte klíč a zaškrtněte všechna oprávnění kromě <strong>Orders - Execute</strong>
          a <strong>Pies - Write</strong>.
        </li>
        <li>Zkopírujte <strong>API key ID</strong> a <strong>Secret key</strong> a vložte je do Portfylu.</li>
      </ol>
      <p>
        Portfyl s klíčem data jen čte. Obchodovat ani převádět peníze neumí, a proto zápisová oprávnění
        nezaškrtáváte. Klíč se ukládá šifrovaně.
      </p>
      <p>
        Při připojení Portfyl klíč ověří u Trading 212. První synchronizace nejdřív načte aktuální pozice a hodnotu
        účtu, takže přehled uvidíte rychle. Celou historii (obchody, dividendy, vklady a výběry) dotahuje na pozadí po
        částech, a proto trvá o něco déle. Jeden klíč patří vždy k jednomu portfoliu, stejný klíč nelze připojit ke
        dvěma portfoliím. Jakmile připojíte skutečný účet, zmizí ukázková data z úvodního nastavení.
      </p>
      <p>
        Synchronizaci spustíte ručně. V nastavení také zapnete automatickou, která běží denně v zadaný čas, nebo po
        zvoleném počtu hodin. Nejkratší možný interval závisí na plánu.
      </p>

      <h3>2. Import CSV exportu z Trading 212</h3>
      <ol>
        <li>V Trading 212 otevřete <strong>History</strong> a zvolte <strong>Export history</strong>.</li>
        <li>Vyberte celé období a všechny typy dat.</li>
        <li>Stažený soubor CSV nahrajte v Portfylu.</li>
      </ol>
      <p>
        Před uložením Portfyl ukáže náhled: kolik řádků se přidá, kolik se odebere a kolik jich už v portfoliu je.
        Teprve potom import potvrdíte. Do 24 hodin ho můžete vrátit zpět, pokud se portfolio mezitím nezměnilo. Soubor
        může mít nejvýše 5 MB.
      </p>
      <p>
        Portfyl bere export z Trading 212 jako úplnou historii účtu, a proto <strong>nahradí obsah portfolia</strong>,
        nepřidá se k němu. Náhled vám ukáže, co by se odebralo. Poznámky, které jste si k obchodům napsali, se při
        nahrazení odstraní. Pokud soubor obsahuje akci, kterou Portfyl neumí přečíst, import se zamítne se seznamem
        problémových řádků a stávající data zůstanou beze změny. Portfyl si také zapamatuje, do kdy export sahá, aby
        na něj mohla navázat synchronizace přes API.
      </p>
      <p>
        Transakce z jiných míst můžete nahrát ve vlastním souboru CSV se
        sloupci <code>date</code>, <code>ticker</code>, <code>type</code>, <code>shares</code>
        a <code>price</code>, volitelně i <code>currency</code>. Typy řádků jsou <code>buy</code>, <code>sell</code>
        a <code>dividend</code>.
      </p>

      <h2>Omezení, o kterých je fér vědět</h2>
      <ul>
        <li>
          <strong>Jen čtení.</strong> Portfyl data od brokera pouze zobrazuje. Nákupy a prodeje děláte dál u
          Trading 212.
        </li>
        <li>
          <strong>Historie z API se může zastavit.</strong> Pokud obsahuje typy korporátních akcí, které Portfyl neumí
          zpracovat automaticky, historie se neimportuje a synchronizace skončí ve stavu „k posouzení“. Aktuální
          pozice a hotovost zůstanou. Dnes Portfyl zpracuje rozdělení akcií (split) a odštěpení (spin-off), jiné
          korporátní akce ne.
        </li>
        <li>
          <strong>CSV nahrazuje portfolio.</strong> Nahrávejte proto soubor s kompletní historií a před potvrzením si
          zkontrolujte náhled.
        </li>
        <li>
          <strong>Názvy v Trading 212 se mohou změnit.</strong> Postup výše odpovídá návodu v Portfylu k 28. 11. 2026.
          Trading 212 může názvy nabídek, oprávnění nebo podobu exportu změnit.
        </li>
        <li>
          <strong>Tržní data jsou z veřejně dostupných zdrojů.</strong> Ceny a údaje o firmách mohou být zpožděné, nebo
          u méně obchodovaných titulů úplně chybět.
        </li>
        <li>
          <strong>Další brokeři.</strong> Kromě Trading 212 umí Portfyl Interactive Brokers, eToro, DEGIRO a XTB, u
          ostatních brokerů použijete vlastní CSV.
        </li>
      </ul>

      <h2>Časté otázky</h2>
      <h3>Umí Portfyl za mě obchodovat?</h3>
      <p>Ne. Portfyl data od brokera pouze čte a zobrazuje.</p>
      <h3>Co se stane po odpojení Trading 212?</h3>
      <p>
        Portfyl smaže uložený klíč a poslední snímek pozic a hotovosti. Transakce, které už v portfoliu jsou,
        zůstávají. Účet i data můžete kdykoli smazat.
      </p>
      <h3>Dá se import vrátit?</h3>
      <p>Import souboru ano, do 24 hodin, pokud se portfolio mezitím nezměnilo.</p>
      <h3>Potřebuji pro Portfyl klíč API?</h3>
      <p>
        Ne. Stačí nahrát export ve formátu CSV, klíč API je jen druhá možnost. Rozdíl je v tom, že CSV nahráváte znovu
        sami, kdykoli chcete mít data aktuální.
      </p>
    </>
  );
}
