// Body of /yield-on-cost/ (see seo/pages/yield-on-cost.js). Product claims were
// checked against the cloud edition code on 2026-11-28 (draft:
// docs/seo/content-drafts/yield-on-cost.md); every number in the worked
// examples was recomputed by hand. The layout owns the h1, the "updated" line,
// the advice note and the call to action.
export default function YieldOnCost() {
  return (
    <>
      <p>
        Tento článek je o yield on cost u dividend z akcií a ETF, ne o výnosu z nemovitostí. V realitách se stejný název
        používá pro roční příjem z nemovitosti vůči nákladům na její pořízení. Tady jde o dividendy.
      </p>
      <p>
        Dividendoví investoři občas řeknou „moje akcie mi vynáší 5 %“, přestože běžný dividendový výnos téže akcie je
        2,5 %. Nelžou, jen mluví o jiném ukazateli: o yield on cost (zkratka YOC, česky výnos z pořizovací ceny). Co
        přesně znamená, jak se počítá a co z něj nevyčtete, popisuje tento článek.
      </p>

      <h2>Co je yield on cost</h2>
      <p>YOC říká, kolik procent z toho, co jste do pozice vložili, vám ročně přinášejí dividendy:</p>
      <p>
        <strong>YOC = roční dividendy z pozice / pořizovací cena pozice × 100</strong>
      </p>
      <p>
        Pořizovací cena je to, co jste za akcie skutečně zaplatili. Při více nákupech se počítá průměr podle počtu
        kusů. Dnešní cena akcie ve vzorci není.
      </p>
      <p>
        <strong>Běžný dividendový výnos</strong> (anglicky current yield) se naopak počítá z dnešní ceny: roční
        dividenda na akcii děleno aktuální cena akcie. Říká, kolik by vám dividenda vynášela, kdybyste akcii koupili
        dnes.
      </p>

      <h2>Příklad s čísly</h2>
      <p>
        Čísla jsou vymyšlená, slouží jen k vysvětlení a nic nenaznačují o skutečných akciích. Koupíte 100 akcií po
        40 USD, celkem za 4&nbsp;000 USD. Firma vyplácí 1,20 USD na akcii ročně. O pět let později vyplácí 2,00 USD
        na akcii a akcie stojí 80 USD.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">Při nákupu</th>
            <th scope="col">Po pěti letech</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Cena akcie</th>
            <td>40 USD</td>
            <td>80 USD</td>
          </tr>
          <tr>
            <th scope="row">Dividenda na akcii za rok</th>
            <td>1,20 USD</td>
            <td>2,00 USD</td>
          </tr>
          <tr>
            <th scope="row">Dividendy ze 100 akcií za rok</th>
            <td>120 USD</td>
            <td>200 USD</td>
          </tr>
          <tr>
            <th scope="row">Yield on cost (z 4&nbsp;000 USD)</th>
            <td>3,0 %</td>
            <td>5,0 %</td>
          </tr>
          <tr>
            <th scope="row">Běžný dividendový výnos</th>
            <td>3,0 %</td>
            <td>2,5 %</td>
          </tr>
          <tr>
            <th scope="row">Hodnota pozice</th>
            <td>4&nbsp;000 USD</td>
            <td>8&nbsp;000 USD</td>
          </tr>
        </tbody>
      </table>
      <p>
        Obě čísla po pěti letech jsou správně. YOC porovnává dividendu s tím, co jste kdysi zaplatili: 200 / 4&nbsp;000
        = 5,0 %. Běžný výnos ji porovnává s tím, kolik je pozice dnes hodna: 2,00 / 80 = 2,5 %. Pokud byste pozici
        prodali za 8&nbsp;000 USD, vzdali byste se příjmu 200 USD, tedy 2,5 % z peněz, které byste měli v ruce.
      </p>

      <h3>Když dokupujete</h3>
      <p>
        Po pěti letech doplníte dalších 100 akcií po 80 USD, tedy za 8&nbsp;000 USD. Pozice má 200 akcií, pořizovací
        cena je 12&nbsp;000 USD a průměr 60 USD na akcii. Roční dividendy při 2,00 USD na akcii jsou 200 × 2,00 =
        400 USD. YOC pozice je 400 / 12&nbsp;000 = 3,33 %, zatímco běžný výnos zůstává 2,5 %. Nové akcie samy
        „vydělávají“ 2,5 %, starší nákup YOC celé pozice táhne nahoru.
      </p>

      <h2>Co yield on cost říká a co ne</h2>
      <p>
        Říká, jak se vyvíjí dividendový příjem z vašich peněz. Pomáhá vidět, jak firma dividendu zvyšuje a jak dlouho
        akcii držíte. Neříká:
      </p>
      <ul>
        <li>
          <strong>Nic o růstu ceny.</strong> Akcie z příkladu zdvojnásobila cenu. Zisk z ceny je 8&nbsp;000 −
          4&nbsp;000 = 4&nbsp;000 USD a v YOC není.
        </li>
        <li>
          <strong>Nic o tom, jestli se držení vyplácí dnes.</strong> Peníze vázané v pozici za 8&nbsp;000 USD vynášejí
          2,5 %, ne 5 %. Při srovnání s alternativou, třeba jinou akcií nebo spořicím účtem, použijte hodnotu pozice,
          ne původní cenu.
        </li>
        <li>
          <strong>Nic o tom, že dividenda zůstane.</strong> YOC počítá s dnešní výší dividendy. Ta se ale může snížit
          nebo zrušit.
        </li>
        <li>
          <strong>Žádný výnos celého portfolia.</strong> YOC je ukazatel příjmu. Celkový výnos, tedy cenu plus
          dividendy, počítají jiné ukazatele, například TWR a XIRR.
        </li>
      </ul>
      <p>
        Pozdější cena akcie do YOC nevstupuje vůbec. Akcie může ztratit polovinu hodnoty a YOC zůstane stejný, dokud
        firma platí stejnou dividendu. Roste, když firma dividendu zvyšuje, nebo když dokoupíte akcie s vyšším běžným
        výnosem, než je dosavadní YOC pozice. Samotné číslo proto o kvalitě investice nic nedokazuje.
      </p>

      <h2>Detaily, na kterých se výpočty liší</h2>
      <p>
        <strong>Hrubé, nebo čisté dividendy?</strong> Z dividend se často strhává srážková daň. Aby čísla šla
        porovnat, používejte pořád totéž. Při hypotetické srážce 15 % by ze 400 USD zbylo 400 × 0,85 = 340 USD a YOC
        pozice by byl 340 / 12&nbsp;000 = 2,83 % místo 3,33 %. Sazba je jen příklad, skutečná závisí na zemi a vaší
        situaci.
      </p>
      <p>
        <strong>Měna.</strong> U zahraniční akcie přepočítáváte kurzy. Pořizovací cena se přepočte kurzem v den nákupu,
        dividenda kurzem v den výplaty. Příklad s vymyšlenými kurzy: 4&nbsp;000 USD při kurzu 22 Kč/USD je 88&nbsp;000 Kč,
        dividenda 200 USD při kurzu 24 Kč/USD je 4&nbsp;800 Kč. YOC v korunách je 4&nbsp;800 / 88&nbsp;000 = 5,45 %,
        v dolarech 5,0 %. Rozdíl vznikl jen pohybem kurzu.
      </p>
      <p>
        <strong>Za jaké období?</strong> Můžete počítat dividendy skutečně přijaté za posledních 12 měsíců, nebo odhad
        na další rok (dividenda na akcii krát počet akcií). Odhad se opírá o údaj, který se může změnit.
      </p>

      <h2>Co z toho ukazuje Portfyl</h2>
      <p>
        Portfyl yield on cost jako samostatné číslo neukazuje a nepočítá. Ukazuje ale údaje, ze kterých si ho spočítáte
        podle vzorce výše. Všechny jsou dostupné ve všech plánech.
      </p>
      <ul>
        <li>
          <strong>Pozice, sloupec Prům. cena.</strong> Průměrná nákupní cena na akcii v měně dané akcie. Počítá se
          průběžným váženým průměrem: při dokoupení se cena váží počtem kusů, při prodeji se z pozice odebere podíl
          nákladů podle průměru.
        </li>
        <li>
          <strong>Pozice, sloupec Dividendy.</strong> Součet všech dividend, které z pozice přišly za celou dobu, ne za
          rok. Je ve zvolené měně a každá platba je přepočtená kurzem ze dne výplaty.
        </li>
        <li>
          <strong>Dividendy, známá nadcházející data.</strong> U držených akcií, jejichž ex-datum teprve přijde, roční
          příjem jako dividendu na akcii krát počet kusů, v měně dané akcie.
        </li>
        <li>
          <strong>Dashboard, karta Pasivní příjem.</strong> Odhad ročního příjmu z dividend vůči aktuální hodnotě
          portfolia. To je běžný výnos, ne YOC.
        </li>
      </ul>
      <p>
        Pro jednu pozici si YOC spočítáte jako roční příjem z kalendáře děleno součinem průměrné ceny a počtu kusů.
        Pozice z příkladu (200 kusů, průměrná cena 60 USD, roční příjem 400 USD) dává 400 / (60 × 200) = 400 / 12&nbsp;000
        = 3,33 %. Obě částky musí být ve stejné měně. U akcií, které kalendář zrovna neukazuje, protože jejich
        další ex-datum zatím není známé, vezměte dividendu na akcii od firmy nebo ze svých záznamů z brokera.
      </p>
      <p>
        Jak se dividendy v Portfylu zobrazují po měsících a jak se počítá odhad, popisuje
        článek <a href="/sledovani-dividend/">sledování dividend</a>. Jak data z brokera dostat do Portfylu,
        popisuje <a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>. Celkový výsledek
        portfolia proti indexu popisuje
        článek <a href="/porovnani-portfolia-s-indexem/">porovnání portfolia s indexem</a>.
      </p>
    </>
  );
}
