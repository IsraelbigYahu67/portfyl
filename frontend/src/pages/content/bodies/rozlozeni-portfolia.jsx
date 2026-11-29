// Body of /rozlozeni-portfolia/ (see seo/pages/rozlozeni-portfolia.js). Every claim
// here was checked against the cloud edition code on 2026-11-28 (draft:
// docs/seo/content-drafts/rozlozeni-portfolia.md). The layout owns the h1, the
// "updated" line, the advice note and the call to action.
export default function RozlozeniPortfolia() {
  return (
    <>
      <p>
        Pět akcií z jednoho oboru, nebo z pěti? Většina portfolia v jedné měně, nebo ve třech? Portfyl rozložení spočítá
        z obchodů, které nahrajete od brokera nebo ve vlastním souboru CSV, a ukáže ho v měně, kterou si zvolíte (Kč,
        USD, EUR, GBP nebo PLN). Pro investora, který počítá v korunách, je zajímavá hlavně měnová expozice: kolik
        portfolia se hýbe s dolarem, eurem nebo librou, i když to z názvů akcií není poznat. Tato stránka popisuje, co z
        rozložení uvidíte, jak se skupiny určují a kde jsou limity.
      </p>

      <h2>Co z rozložení uvidíte a kde</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Pohled</th>
            <th scope="col">Kde v aplikaci</th>
            <th scope="col">Dostupnost</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Pozice: váha a hodnota každé držené pozice</th>
            <td>Stránka Alokace</td>
            <td>Ve všech plánech</td>
          </tr>
          <tr>
            <th scope="row">Sektory</th>
            <td>Stránka Alokace, karta Alokace podle sektorů</td>
            <td>Ve všech plánech</td>
          </tr>
          <tr>
            <th scope="row">Typ aktiva (akcie, ETF, fondy a další)</th>
            <td>Stránka Alokace, karta Typ aktiva</td>
            <td>Ve všech plánech</td>
          </tr>
          <tr>
            <th scope="row">Měny</th>
            <td>Stránka Alokace, karta Měnová expozice</td>
            <td>Ve všech plánech</td>
          </tr>
          <tr>
            <th scope="row">Země, a také sektory a kategorie s přepínačem a celkovým ziskem</th>
            <td>Karta Složení portfolia na dashboardu</td>
            <td>Jen v placených plánech</td>
          </tr>
          <tr>
            <th scope="row">Cílové váhy a odchylka od nich</th>
            <td>Stránka Alokace, dole</td>
            <td>Ve všech plánech</td>
          </tr>
        </tbody>
      </table>
      <p>
        Rozložení podle zemí tedy najdete jen na dashboardu a jen v placených plánech. Co je v kterém plánu, najdete v
        ceníku na <a href="/">úvodní stránce</a>.
      </p>
      <p>
        Hodnota pozice je aktuální cena krát počet kusů, přepočtená aktuálním kurzem do zvolené měny. Zobrazovanou měnu
        změníte v nastavení. Váhy se proto mění i beze změny počtu kusů: stačí, aby se pohnuly ceny nebo kurzy.
      </p>
      <p>
        Na stránce Alokace se v grafu skupiny s váhou do 2 % sloučí do jedné položky „Ostatní“ a její členy uvidíte po
        najetí myší. Karta Složení portfolia na dashboardu ukazuje nejvýše osm skupin. Pokud o hotovosti
        portfolio ví (z napojení Trading 212 nebo z vkladů a výběrů v historii), objeví se jako samostatná skupina u
        sektorů, typů aktiv a měn. U zemí ne, protože hotovost žádnou zemi nemá.
      </p>

      <h2>Měnová expozice pro investora v korunách</h2>
      <p>
        Hodnota portfolia v korunách se mění nejen s cenami akcií, ale i s kurzem. Karta Měnová expozice proto ukazuje,
        na kolik portfolia se každá měna podílí. Měnou se tu myslí <strong>měna, ve které se cenný papír obchoduje</strong>.
        Není to měna, ve které firma vydělává, a není to ani měna zobrazení. Akcie americké firmy kótovaná v dolarech
        patří do dolarů, ať prodává kdekoli. Akcie kótované v Londýně v pencích Portfyl přepočte na libry. Hotovost se
        počítá ve své měně.
      </p>
      <p>Příklad s vymyšlenými čísly, portfolio za 200 000 Kč:</p>
      <table>
        <thead>
          <tr>
            <th scope="col">Měna</th>
            <th scope="col">Co v ní je</th>
            <th scope="col">Hodnota</th>
            <th scope="col">Váha</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">USD</th>
            <td>akcie kótované v dolarech</td>
            <td>100 000 Kč</td>
            <td>50 %</td>
          </tr>
          <tr>
            <th scope="row">EUR</th>
            <td>ETF kótovaný v eurech</td>
            <td>60 000 Kč</td>
            <td>30 %</td>
          </tr>
          <tr>
            <th scope="row">CZK</th>
            <td>česká akcie 20 000 Kč a hotovost 20 000 Kč</td>
            <td>40 000 Kč</td>
            <td>20 %</td>
          </tr>
        </tbody>
      </table>
      <p>
        Když koruna vůči dolaru posílí, hodnota amerických akcií v korunách klesne, i když jejich cena v dolarech
        zůstane. Měnová expozice ukazuje, kolik portfolia na takový pohyb reaguje. Neříká, jaká má být správná
        hodnota.
      </p>
      <p>
        Pozor na jednu věc. Měna znamená měnu kótace, ne měnu aktiv uvnitř fondu. ETF na americké akcie kótovaný v
        eurech se v tabulce počítá jako euro, a Portfyl neřeší ani to, jestli je fond měnově zajištěný. Skutečná expozice
        vůči dolaru může být vyšší, než karta ukazuje.
      </p>

      <h2>Jak se skupiny určují a co Portfyl nedělá</h2>
      <ul>
        <li>
          <strong>Sektor a země pocházejí z veřejně dostupných údajů o firmě.</strong> U jednotlivých akcií jde o sektor
          a zemi firmy. Názvy přebírá ze zdroje, takže jsou anglicky (například Technology).
        </li>
        <li>
          <strong>ETF se nerozpadá na své složky.</strong> Portfyl nedělá takzvaný pohled dovnitř fondu a celý ETF patří
          do jedné skupiny. U ETF a fondů, které sektor nemají, se jako sektor použije kategorie fondu, a pokud ji
          zdroj nemá, skupina „Diversified ETF“. U země se použije region nebo trh fondu, a pokud chybí, „Other“.
          Portfolio, které je z velké části ETF, proto může u sektorů a zemí vypadat méně rozprostřené, než ve
          skutečnosti je.
        </li>
        <li>
          <strong>Typ aktiva vychází z druhu cenného papíru.</strong> Rozlišuje se například akcie (Stocks), ETF (ETFs),
          fondy (Funds), kryptoměny (Crypto) nebo dluhopisy (Bonds). Nejde o rozdělení na akcie, dluhopisy a další třídy
          aktiv, jak ho znají správci majetku.
        </li>
        <li>
          <strong>Váhy nejsou všude počítané ze stejného základu.</strong> Váha pozice vychází z hodnoty držených pozic
          bez hotovosti. U sektorů, typů aktiv a měn je hotovost součástí základu, takže stejná akcie může mít na dvou
          místech trochu jinou váhu. Váhy zemí se počítají jen z pozic.
        </li>
        <li>
          <strong>Údaje ze zdroje mohou být neúplné nebo zpožděné.</strong> U méně obchodovaných titulů sektor nebo země
          chybí a pozice skončí ve skupině „Other“. Pokud pro pozici není cena, počítá se s její hodnotou 0 a v tabulce
          pozic je označená jako „bez ceny“. Zastaralá cena je označená také.
        </li>
        <li>
          <strong>Portfyl rozložení jen ukazuje.</strong> Neříká, jaké rozložení je správné, a neobchoduje.
        </li>
      </ul>

      <h2>Cílové váhy a odchylka</h2>
      <p>
        Pro pozice si můžete nastavit cílové váhy v procentech, případně je sdružit do vlastních skupin. Cíl se zadává
        u konkrétní pozice (tickeru), ne u sektoru nebo měny. Součet nesmí přesáhnout 100 %, ale nemusíte nastavit
        všechno najednou a uložit můžete i neúplný plán. K dispozici je také tlačítko, které cíle předvyplní
        aktuálními váhami. Portfyl pak ukáže, o kolik procentních bodů se skutečná váha od cíle liší a o jakou hodnotu
        by se pozice musela změnit, aby cíle dosáhla. Pozice, které cíl nemají, se v přehledu ukážou také, jen bez
        odchylky. Váhy u cílů se počítají z pozic bez hotovosti.
      </p>
      <p>
        Je to nástroj na hlídání vlastního plánu. Neříká, jaké cílové váhy zvolit.
      </p>

      <h2>Časté otázky</h2>
      <h3>Rozpadá Portfyl ETF na jednotlivé firmy, země a sektory?</h3>
      <p>
        Ne. Celý ETF se počítá jako jedna pozice v jedné skupině, podle jeho kategorie a regionu, které uvádí zdroj dat.
      </p>
      <h3>Proč se váhy změnily, i když jsem nic neobchodoval?</h3>
      <p>
        Váhy se počítají z aktuálních cen a kurzů. Akcie, která vzroste, má na portfoliu větší váhu než dřív, a
        kurzový pohyb mění váhu pozic v cizích měnách.
      </p>
      <h3>Proč u stejné akcie vidím trochu jinou váhu na dvou místech?</h3>
      <p>
        Váha pozice se počítá bez hotovosti, váha v sektorech, typech aktiv a měnách s hotovostí, pokud o ní Portfyl ví.
      </p>
      <h3>Kde najdu rozložení podle zemí?</h3>
      <p>
        V kartě Složení portfolia na dashboardu, kde přepínáte mezi sektory, zeměmi a kategoriemi. Je součástí placených
        plánů.
      </p>

      <h2>Související</h2>
      <p>
        Jak se portfolio vyvíjí a jak si stojí proti indexu, popisuje
        článek <a href="/vykonnost-portfolia-vs-benchmark/">výkonnost portfolia a srovnání s indexem</a>, případně
        stránka <a href="/porovnani-portfolia-s-indexem/">porovnání portfolia s indexem</a>. Kolik z portfolia plyne na
        dividendách, ukazuje <a href="/sledovani-dividend/">sledování dividend po měsících</a>. Jak data z Trading 212
        dostat do Portfylu, vysvětluje
        stránka <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>.
      </p>
    </>
  );
}
