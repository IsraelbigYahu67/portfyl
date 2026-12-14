# SEO S1: registrace portfyl.com ve vyhledávačích (návod krok za krokem)

Datum: 2026-12-14. Plán: `docs/superpowers/plans/2026-11-09-portfyl-seo.md`, úkol **S1**.
Pro koho: vlastník webu, který nemusí nic programovat. Každá položka má stejný tvar jako
v `CHECK.md`: **Proč**, **Postup**, **Má vyjít**, **Stav** (zůstává prázdný, vyplní ho vlastník:
datum, kdo, skutečný výsledek).

## Co už víme (stav v gitu a na živém webu k 2026-12-14)

- **Seznam:** v gitu je jen ověřovací značka. Commit `6a604f3` (2026-11-22) přidal na **úvodní
  stránku** `https://portfyl.com/` (jen tam) značku
  `<meta name="seznam-wmt" content="QTkK…DQd2" />` (zdroj: `frontend/src/seo/publicPages.js`,
  konstanta `SEZNAM_VERIFICATION`). Dnes (curl na živý web) tam značka **je**. To znamená, že
  někdo ve Seznam Webmasteru web přidal a značku vygeneroval. **Neví se**, jestli ověření
  v Seznamu doběhlo ani jestli je odeslaná sitemap. Pozor: když ve Seznamu vygeneruješ novou
  značku, stará přestane platit a ověření zmizí (komentář v kódu).
- **Google Search Console a Bing Webmaster Tools:** v repozitáři o nich nic není. Považuj je za
  **neregistrované**, dokud to nezapíšeš do `docs/operations/` (viz konec dokumentu).
- **Sitemap:** `https://portfyl.com/sitemap.xml` odpovídá 200 a je v `robots.txt` na řádku
  `Sitemap: https://portfyl.com/sitemap.xml`. Obsahuje 38 adres (3 úvodní stránky a 35
  zaregistrovaných stránek), viz `docs/operations/2026-12-14-seo-performance.md`.
- **Co se nemá do vyhledávačů dostat:** `app.portfyl.com` a přihlášená část jsou schválně
  `noindex`. Registruj **jen `portfyl.com`**, nikdy ne `app.portfyl.com`.

Doporučené pořadí: 1. Google, 2. Bing (importem z Googlu, je to nejrychlejší), 3. Seznam
(dokončit to, co už začalo), 4. rozhodnout o IndexNow.

---

## S1.1 Google Search Console (doménová vlastnost)

- **Proč:** jediný přímý pohled na to, které stránky Google zná, kolik jich indexoval a na jaké
  dotazy se zobrazujete. Plán (oddíl 6) na tom staví měření a klíčová slova pro další stránky.
  Doménová vlastnost pokryje `portfyl.com`, `www`, http i https najednou.
- **Postup:**
  1. Otevři https://search.google.com/search-console a přihlas se Google účtem, který chceš mít
     jako správce webu (doporučení: firemní/projektový účet, ne osobní).
  2. Vlevo nahoře klikni na výběr vlastnosti a zvol **Přidat vlastnost**.
  3. V levém sloupci **Doména** (ne „Předpona adresy URL“) zadej `portfyl.com` (bez `https://`)
     a klikni **Pokračovat**.
  4. Zobrazí se okno s **TXT záznamem** (dlouhý řetězec začínající `google-site-verification=`).
     Klikni **Kopírovat**. Okno nech otevřené.
  5. V jiném okně otevři Cloudflare: https://dash.cloudflare.com, vyber doménu `portfyl.com`,
     vlevo **DNS → Záznamy** a klikni **Přidat záznam**.
  6. Vyplň: **Typ** `TXT`, **Název** `@`, **Obsah** vlož zkopírovaný řetězec, **TTL** Auto.
     Ulož (**Uložit**). Poznámka: u TXT záznamu nic „neproxyuje“, oranžový oblak tu není.
  7. Vrať se do Search Console a klikni **Ověřit**. Podle nápovědy Googlu může nový záznam
     naskočit i za den až tři; když se objeví „Ověřovací záznam DNS TXT nebyl nalezen“, počkej
     a zkus to znovu.
  8. **Záznam v Cloudflare nemaž.** Kdyby zmizel, ověření se ztratí.
  9. Po ověření: vlevo **Sitemapy**, do pole „Přidat novou sitemapu“ napiš `sitemap.xml`
     (celá adresa je `https://portfyl.com/sitemap.xml`) a klikni **Odeslat**.
  10. Dej Googlu pár hodin až dní. Pak v **Sitemapy** zkontroluj stav a v **Stránky**
      (Indexování stránek) počet indexovaných adres.
- **Má vyjít:** v Search Console je vlastnost `portfyl.com` s ověřením „Doména“. V **Sitemapy**
  je `sitemap.xml` ve stavu **Úspěch** a „Zjištěné stránky“ ukazuje **38** (nebo číslo blízké 38;
  zdroj čísla: živá sitemap 2026-12-14). Chybová hlášení u sitemapy nejsou.
- **Stav:**

### Poznámka k oprávnění (kdo smí co)
Do Search Console přidej druhého správce, kdyby se účet ztratil (**Nastavení → Uživatelé
a oprávnění → Přidat uživatele**). Je to jediné, co nelze obnovit bez přístupu.

---

## S1.2 Bing Webmaster Tools (import z Google Search Console)

- **Proč:** Bing je zdroj dat pro několik asistentů a vyhledávačů mimo Google. Import z Google
  Search Console přenese ověřený web i sitemapy bez dalšího zásahu do DNS.
- **Předpoklad:** hotová položka S1.1 (web je ověřený v Googlu).
- **Postup:**
  1. Otevři https://www.bing.com/webmasters a přihlas se Microsoft, Google nebo Facebook účtem.
  2. Na stránce **Moje weby** (My Sites) / **Přidat web** klikni na **Importovat**
     (nabídka „Import from Google Search Console“).
  3. Přihlas se do Googlu stejným účtem jako v S1.1 a v okně souhlasu klikni **Povolit**
     (Bing uvidí jen seznam ověřených webů a sitemap, ne vaše analytická data).
  4. V seznamu zaškrtni `portfyl.com` a klikni **Importovat**. Web se ověří automaticky.
  5. Otevři web v Bingu, vlevo **Sitemapy**. Je-li tam `https://portfyl.com/sitemap.xml`
     z importu, je hotovo. Není-li, klikni **Odeslat sitemap** a vlož tuto adresu.
  6. Poznámka: Bing čas od času znovu zkontroluje, že máš přístup v Search Console. Když
     přístup zrušíš, ověření zmizí; pak web ověř jinak (DNS TXT záznam v Cloudflare).
- **Má vyjít:** `portfyl.com` je v seznamu webů v Bing Webmaster Tools se stavem ověřeno
  a v **Sitemapách** je `sitemap.xml` bez chyby.
- **Stav:**
- **Zdroj postupu:** oficiální blog Bingu o importu z Search Console
  (https://blogs.bing.com/webmaster/september-2019/Import-sites-from-Search-Console-to-Bing-Webmaster-Tools),
  ověřeno jen vyhledáním 2026-12-14, názvy tlačítek v dnešním rozhraní **neověřeno**.

---

## S1.3 Seznam Webmaster (dokončit rozdělané ověření a odeslat sitemapu)

- **Proč:** Seznam má v Česku dvouciferný podíl (plán, oddíl 3.1) a kvůli němu se web
  prerenderuje. Ověřovací značka už v kódu je; chybí potvrdit, že ověření
  dopadlo, a dostat k Seznamu sitemapu.
- **Postup:**
  1. Najdi Seznam Webmaster (nástroj Seznamu pro weby, v některých zdrojích „Seznam Reporter“,
     adresa podle třetích stran https://reporter.seznam.cz; **nepodařilo se potvrdit z oficiální
     nápovědy Seznamu**, ověř vyhledáním „Seznam Webmaster“) a přihlas se účtem Seznamu,
     pod kterým byl web přidaný v listopadu.
  2. Zkontroluj, že je v seznamu **`https://portfyl.com/`** (s `https`, bez `www`) a že má stav
     **ověřeno**. Když se při přidání webu požaduje ověření, zvol způsob **meta značka**; značka
     už na úvodní stránce je. **Pozor:** nevybírej „vygenerovat novou značku“, stará v kódu by
     přestala platit a musela by se změnit i v `frontend/src/seo/publicPages.js` a nasadit.
  3. Když stav „ověřeno“ není, klikni na **Ověřit** u webu. Když to nejde, ověř, že značka
     je na živé stránce: v terminálu spusť
     `curl -s https://portfyl.com/ | grep seznam-wmt`
     (má vypsat řádek `<meta name="seznam-wmt" content="…" />`). Je-li značka na webu, ale
     Seznam ji nevidí, napiš to Claudovi i s textem chyby.
  4. Najdi v nástroji část pro **sitemapu** (název se může lišit) a odešli
     `https://portfyl.com/sitemap.xml`. Najdeš-li takovou možnost jen jinde, není to chyba:
     Seznam sitemapu podle starého článku Lupy čte i sám z `robots.txt`, kde řádek
     `Sitemap:` je (https://www.lupa.cz/clanky/robot-seznamu-zpracovava-sitemap-xml/,
     starší zdroj, aktuálnost **neověřeno**).
  5. Nenajdeš-li odeslání sitemapy, nevadí to. Důležité je ověření vlastnictví a to, že robot
     může stránky číst (`robots.txt` Seznambot povoluje,
     baseline 2026-11-22).
- **Má vyjít:** `https://portfyl.com/` je ve Webmasteru Seznamu jako ověřený web a sitemap je
  buď odeslaná, nebo je zapsáno „v nástroji není, čte se z robots.txt“. Do týdne až dvou se
  začnou objevovat statistiky.
- **Stav:**

---

## S1.4 IndexNow: rozhodnutí (nic se nezapíná bez souhlasu)

IndexNow je protokol, kterým web **sám oznámí**, že se adresa změnila, místo čekání na robota.

- **Podporuje ho Bing?** Ano. Stránka Bingu o IndexNow ho popisuje a Bing Webmaster Tools umí
  ukázat, jestli se vaše adresy přes IndexNow přijaly
  (https://www.bing.com/indexnow/getstarted, přečteno 2026-12-14).
- **Podporuje ho Seznam?** Podle oficiálních často kladených otázek IndexNow
  (https://www.indexnow.org/faq, přečteno 2026-12-14) je Seznam.cz uveden mezi účastníky
  s vlastním koncovým bodem `search.seznam.cz`. Stránka s dokumentací (indexnow.org/documentation)
  Seznam nejmenuje. **Seznam sám to na své nápovědě nepotvrdil** (nenalezeno) — berte jako
  „uvedeno u IndexNow, neověřeno u Seznamu“. Jeden odeslaný požadavek se sdílí mezi všemi
  účastníky, nemusí se posílat zvlášť.
- **Google?** Není uveden mezi účastníky (FAQ ho nejmenuje). Pro Google slouží jen sitemap
  a Search Console.
- **Co by to vyžadovalo:** vygenerovat klíč, umístit textový soubor s klíčem do kořene webu
  (`https://portfyl.com/<klic>.txt`) a po každém nasazení poslat změněné adresy. To je **změna
  kódu** (soubor v `frontend/public/` a krok v nasazení), tedy ne dnešní úkol. Jiná možnost:
  Cloudflare má funkci „Crawler Hints“, která IndexNow používá sama (v panelu Cloudflare
  v Caching → Configuration; **umístění a dostupnost v tarifu neověřeno**).
- **Doporučení:** zatím **nezapínat**. Web má 38 adres, mění se zřídka a sitemap stačí. Vrátit se
  k tomu, až bude hotová registrace S1.1 až S1.3 a až se bude nasazovat často nebo až v Bing
  Webmaster uvidíš, že se nové stránky indexují pomalu.
- **Stav rozhodnutí (vyplní vlastník):**

---

## Co zapsat po dokončení do `docs/operations/`

Vytvoř (nebo požádej Claudea) soubor `docs/operations/2026-12-XX-seo-registrace-hotovo.md`
(Claude pak aktualizuje plán a `needs_user`). Do souboru zapiš:

1. Datum a kdo registraci dělal.
2. Pro každou službu (Google, Bing, Seznam): jaký účet je správce (**ne heslo**), jak je web
   ověřen (DNS TXT / import / meta značka), zda je sitemap odeslaná a její stav.
3. Počet zjištěných adres u sitemapy v Googlu a v Bingu a datum, kdy jsi to četl.
4. První čísla z **Stránky/Indexování**: kolik adres indexováno, kolik vyloučeno a proč.
5. Rozhodnutí o IndexNow (ano / ne / později) a důvod.
6. Datum, kdy se do Search Console podíváš znovu (plán: první měsíc týdně, potom měsíčně) a kam
   se ukládají týdenní čísla (impressions, kliky, dotazy).
7. Kdyby se měnila ověřovací značka Seznamu: zapsat, že se musela změnit v
   `frontend/src/seo/publicPages.js` a nasadit.

Až bude hotovo, Claude označí v plánu `2026-11-09-portfyl-seo.md` úkol S1 jako hotový
a odstraní první položku z `needs_user`.

## Related

- Hub: [[Frontend structure]] · [[Deploy and operations]]
- Plán: [[superpowers/plans/2026-11-09-portfyl-seo]]
- Naměřeno: [[operations/2026-11-22-seo-baseline]] · [[operations/2026-12-14-seo-performance]]
