// Body of /zdroje-dat-a-soukromi/ (see seo/pages/zdroje-dat-a-soukromi.js). Every
// claim was re-checked against the cloud edition code and the legal texts on
// 2026-12-14 (draft: docs/seo/content-drafts/zdroje-dat-a-soukromi.md). The layout
// owns the h1, the "updated" line and the call to action. This page is a summary:
// the binding text is the privacy policy and the terms, and the page says so.
// On purpose it names no market-data vendor and no hosting region, and it does
// not state whether product analytics is on, only that it needs consent.
export default function ZdrojeDatASoukromi() {
  return (
    <>
      <p>
        Tato stránka stručně shrnuje, odkud Portfyl bere tržní data, co ukládá o vašem portfoliu, jak data chrání a jak
        je smažete. Závazné znění jsou <a href="/privacy?lang=cs">zásady ochrany osobních údajů</a> a
        {" "}<a href="/terms?lang=cs">obchodní podmínky</a>. Pokud by se toto shrnutí od nich lišilo, platí ony.
      </p>

      <h2>Tržní data: ceny, kurzy, dividendy</h2>
      <p>
        Aktuální ceny akcií a ETF, denní historie, měnové kurzy, data o dividendách a hodnoty indexů pocházejí od
        poskytovatelů tržních dat třetích stran. Portfyl je sám nevytváří ani neověřuje. Z těchto dat se pak počítá
        výnos, přepočet měn a dividendy, jak popisuje <a href="/metodika-vypoctu/">metodika výpočtů</a>.
      </p>
      <ul>
        <li>
          <strong>Ceny mohou být zpožděné.</strong> U ceny aplikace ukazuje, odkud je a z jaké doby. Historie používá
          denní zavírací ceny.
        </li>
        <li>
          <strong>Data třetích stran mohou chybět nebo být nepřesná</strong>, hlavně u méně obchodovaných titulů.
          Chybějící cena znamená neúplnou křivku nebo pozici oceněnou nulou.
        </li>
        <li>
          <strong>Při výpadku zdroje dat ukážeme poslední známou cenu.</strong> Když poskytovatel přestane odpovídat,
          Portfyl místo nuly zobrazí poslední cenu, kterou dostal, a čas, kdy ji stáhl. Poslední známou cenu
          si pamatuje jen omezenou dobu (nejvýše 24 hodin), potom cena chybí.
        </li>
        <li>
          <strong>Zdrojům tržních dat neposíláme vaše osobní údaje ani obsah portfolia.</strong> Dostávají jen tickery
          nebo identifikátory cenných papírů (například ISIN) a časová období, ne vaše jméno, e-mail, počty kusů ani
          ceny.
        </li>
      </ul>

      <h2>Data od vašeho brokera</h2>
      <p>Data dostanete do Portfylu dvěma způsoby:</p>
      <ul>
        <li>
          <strong>Souborem:</strong> Trading 212 (CSV), Interactive Brokers (Flex XML), Degiro (CSV), XTB (XLSX) nebo
          vlastní CSV.
        </li>
        <li>
          <strong>Připojením přes API:</strong> Trading 212, Interactive Brokers a eToro. Klíč k API zadáváte vy.
        </li>
      </ul>
      <p>Co o vašem portfoliu ukládáme:</p>
      <ul>
        <li>
          transakce: nákupy, prodeje, dividendy, vklady, výběry, poplatky, úroky, převody měn a splity, s daty, cenami,
          měnami a kurzy;
        </li>
        <li>hotovost a aktuální pozice, které hlásí broker;</li>
        <li>stav připojení a synchronizace;</li>
        <li>klíč k API brokera, zašifrovaný;</li>
        <li>místo čísla účtu u brokera jen nevratný otisk, podle kterého poznáme stejný účet;</li>
        <li>vaše poznámky k obchodům a cílové váhy, pokud je zadáte.</li>
      </ul>
      <p>
        U připojení k Trading 212 si nakrátko ukládáme i surová data z historie, která potřebujeme k dokončení a
        kontrole importu. Smažeme je 14 dní po skončení synchronizace, starší podklady ke kontrole nejpozději po 90
        dnech. Poslední podklad ke kontrole u každého připojení zůstává, dokud existuje účet.
      </p>
      <p>
        <strong>Portfyl data jen čte.</strong> Nezadává obchodní pokyny ani příkazy k výběru. Pro Portfyl vytvořte u
        brokera klíč jen s právem čtení, pokud to broker umožňuje. Když brokera v Portfylu odpojíte, uložený klíč se
        smaže. Klíč můžete kdykoli zneplatnit i přímo u brokera. Jak vypadá import z Trading 212, popisuje stránka
        {" "}<a href="/sledovani-portfolia-trading-212/">sledování portfolia z Trading 212</a>.
      </p>

      <h2>Jak data chráníme</h2>
      <ul>
        <li>
          <strong>Klíče k brokerům</strong> a adresy webhooků pro upozornění ukládáme šifrovaně, šifruje je Google Cloud
          KMS. Nezapisujeme je do provozních záznamů ani do exportů dat.
        </li>
        <li>
          <strong>Šifrované spojení.</strong> Portfyl se používá přes HTTPS. Přihlašovací cookie skripty stránky
          nepřečtou.
        </li>
        <li>
          <strong>Oddělení uživatelů.</strong> Data každého uživatele jsou od ostatních oddělena dvakrát: v aplikaci a
          přímo v databázi (zabezpečení na úrovni řádků).
        </li>
        <li>
          <strong>Přihlášení.</strong> Heslo zadáváte službě Firebase Authentication od Googlu, Portfyl ho neukládá.
          Portfyl si u přihlášené relace ukládá jen otisk, ne samotný token. Relace vyprší po 30 dnech, nebo po 14
          dnech bez použití. Odhlásit se můžete ze všech ostatních zařízení najednou a změna hesla ostatní relace
          odhlásí. Když se k účtu někdo přihlásí z nového zařízení nebo země, upozorníme vás e-mailem.
        </li>
        <li>
          <strong>Provozní záznamy</strong> neobsahují obsah portfolia ani tajné údaje a uchováváme je 30 dní.
        </li>
        <li>
          <strong>Ochrana registrace.</strong> Při vytvoření nového účtu může proběhnout kontrola proti robotům
          (Cloudflare Turnstile).
        </li>
        <li>
          <strong>Kdo data zpracovává a kde.</strong> Seznam dodavatelů, místa zpracování a záruky při předání mimo EU
          jsou v <a href="/privacy?lang=cs">zásadách ochrany osobních údajů</a>. Technická opatření shrnuje stránka
          {" "}<a href="/security?lang=cs">Zabezpečení</a>.
        </li>
      </ul>

      <h2>Co s vašimi daty neděláme</h2>
      <ul>
        <li>
          <strong>Neprodáváme je.</strong>
        </li>
        <li>
          <strong>Nepoužíváme reklamní ani sledovací cookies třetích stran.</strong>
        </li>
        <li>
          <strong>Neposíláme je žádnému AI asistentovi.</strong> Portfyl AI asistenta neobsahuje. Dřívější asistent byl
          v říjnu 2026 odstraněn a s ním i uložené klíče a nastavení.
        </li>
        <li>
          <strong>Nedostanete e-maily, které si nevyžádáte.</strong> E-maily k účtu posíláme vždy: ověření e-mailu,
          obnovení hesla, upozornění na změnu hesla, na přihlášení z nového zařízení nebo země a oznámení o smazání
          účtu. Pokud máte předplatné, dostanete i e-maily k předplatnému a platbám. Volitelné e-maily, například
          úvodní tipy a připomínky, se posílají jen tehdy, když si je sami zapnete v Nastavení. Ve výchozím stavu jsou
          vypnuté a z každého se můžete odhlásit.
        </li>
        <li>
          <strong>Analytiku používání spouštíme jen s vaším souhlasem.</strong> Používáme službu PostHog v evropské
          variantě. Nahrávání obrazovky je vypnuté a nikdy nesbíráme e-mail, jméno, obsah portfolia, transakce, částky
          ani poznámky. Po přihlášení události spojujeme jen s interním identifikátorem účtu. Pokud analytiku odmítnete
          nebo se ještě nerozhodnete, neodesílá se do ní nic. Volbu můžete kdykoli změnit v nastavení cookies.
        </li>
      </ul>

      <h2>Export a smazání dat</h2>
      <p>
        <strong>Export.</strong> Data svého pracovního prostoru si stáhnete v Nastavení v části Data a soukromí, buď
        jako JSON, nebo jako ZIP se soubory CSV pro tabulkový procesor.
      </p>
      <p>
        <strong>Smazání účtu.</strong> Účet smažete v Nastavení v části Data a soukromí. Přečtete si upozornění
        (pokračovat jde až po 10 sekundách), opíšete název svého pracovního prostoru a znovu potvrdíte svou identitu
        heslem, případně přes Google. Smazání pak proběhne <strong>okamžitě a nejde vrátit</strong>. Z databáze zmizí
        portfolia, transakce, poznámky, připojení k brokerům i vaše přihlašovací identita. Ze záloh databáze zmizí
        nejpozději do 7 dní. Máte-li aktivní předplatné, smazáním se ukončí; co se stane s platbou, uvádějí
        {" "}<a href="/terms?lang=cs">obchodní podmínky</a>.
      </p>
      <p>Co po smazání zůstane a jak dlouho:</p>
      <ul>
        <li>
          jednosměrné otisky e-mailu a údajů o brokerovi, které brání opakovanému zkušebnímu období: 90 dní, otisk IP
          adresy 30 dní (nejde o samotné údaje, jen o otisky);
        </li>
        <li>doklady a platební údaje u platebního partnera, který je spravuje sám;</li>
        <li>technické záznamy o oznámeních od platebního partnera (bez jména, e-mailu a platebních údajů);</li>
        <li>záznam o provedeném smazání, jen s náhodnými identifikátory a časem: 30 dní;</li>
        <li>záznamy o doručení e-mailů u odesílací služby;</li>
        <li>analytický profil, pokud jste s analytikou souhlasili: nejvýše 1 rok;</li>
        <li>komunikace s podporou: 1 rok od vyřízení;</li>
        <li>provozní záznamy: 30 dní.</li>
      </ul>
      <p>
        Úplný seznam je v <a href="/privacy?lang=cs">zásadách ochrany osobních údajů</a>.
      </p>

      <h2>Kontakt</h2>
      <p>
        Dotazy k datům, žádosti podle GDPR i hlášení bezpečnostních chyb posílejte na
        {" "}<a href="mailto:support@portfyl.com">support@portfyl.com</a>. Zpět na <a href="/">úvodní stránku</a>.
      </p>
    </>
  );
}
