# SEO a výkon na živém webu, měření 2026-12-14

Tohle je první měření, které opravdu obsahuje **Performance skóre Lighthouse**.
V `docs/operations/2026-11-22-seo-baseline.md` se Performance neměřilo (nástroj ho
tehdy nevracel a spuštění Lighthouse CLI systém nepovolil), proto tam stálo
„unverified“. Cíl je z plánu `docs/superpowers/plans/2026-11-09-portfyl-seo.md`
(sekce 6): **mobilní Lighthouse SEO 100 a Performance >= 90 na každé veřejné
stránce**.

Měřeno 2026-12-14 z počítače v České republice proti živému `https://portfyl.com`.
Všechno bylo jen čtení (`curl`, Lighthouse). Nic se neměnilo.

## Shrnutí

Cíl je splněný na všech 6 změřených stránkách. Nic není pod 90.

| Stránka | Performance (2 běhy) | SEO | Accessibility | Cíl Performance >= 90 | Cíl SEO 100 |
|---|---|---|---|---|---|
| `/` (cs) | 99, 100 | 100 | 100 | ano | ano |
| `/en/` | 99, 99 | 100 | 100 | ano | ano |
| `/de/` | 99, 98 | 100 | 100 | ano | ano |
| `/sledovani-portfolia-trading-212/` (český návod) | 100, 100 | 100 | 100 | ano | ano |
| `/en/trading-212-portfolio-tracker/` (anglická stránka) | 100, 100 | 100 | 100 | ano | ano |
| `/kalkulacky/xirr/` (kalkulačka) | 100, 98 | 100 | 100 | ano | ano |

Další věci, které se kontrolovaly:

| Kontrola | Výsledek |
|---|---|
| Hlavičky (`robots.txt`, `sitemap.xml`, 404, přesměrování) | všechno podle plánu, viz sekce „Kontrola hlaviček“ |
| Sitemap vs. registr stránek | **38 URL v sitemapě = 35 registrovaných stránek + 3 landingy**, nic nechybí, nic navíc |
| 38 URL ze sitemapy | všech 38 odpovídá 200 |

Důležité omezení: je to **laboratorní měření** (jedno místo, simulované
zpomalení). Neříká nic o skutečných uživatelích (Core Web Vitals z Chrome UX
Report). Ty půjdou vidět až v Search Console, až bude zapojená (úkol S1, stále
otevřený).

## Jak se měřilo

Nástroj: Lighthouse **13.8.0** (stažený přes `npx`), Chrome **159**, mobilní
preset (výchozí), zpomalení „simulate“ (Lighthouse výchozí: pomalé 4G a 4x
zpomalení procesoru). Každá adresa **2x po sobě**, jedno po druhém (ne
paralelně, aby se běhy nerušily).

Přesný příkaz (jedna adresa, jeden běh):

```
CHROME_PATH="C:/Program Files/Google/Chrome/Application/chrome.exe" \
npx -y lighthouse https://portfyl.com/ \
  --output=json --output-path=<soubor>.json \
  --chrome-flags="--headless=new --no-sandbox" \
  --only-categories=performance,seo,accessibility --quiet
```

Čísla se z JSON souborů vytáhla malým skriptem v Node. Celé reporty jsou jen
lokálně (v odkládací složce relace), nejsou v gitu.

Hlavičky: `curl.exe -sI <url>`. Sitemapa: `curl.exe -s`, pak se spočítaly
`<loc>` a porovnaly se s `frontend/src/seo/pages/index.js`.

## Lighthouse, všechny běhy

LCP = za jak dlouho se objeví největší prvek, CLS = skákání obsahu, TBT = jak
dlouho je stránka zaseklá při načítání skriptů, FCP = první vykreslený obsah,
SI = Speed Index. „Dobré“ hranice podle Googlu: LCP <= 2,5 s, CLS <= 0,1,
TBT <= 200 ms.

| URL | Běh | Perf | SEO | A11y | LCP | CLS | TBT | FCP | SI |
|---|---|---|---|---|---|---|---|---|---|
| `/` | 1 | 99 | 100 | 100 | 1,81 s | 0,000 | 76 ms | 0,98 s | 1,90 s |
| `/` | 2 | 100 | 100 | 100 | 1,93 s | 0,000 | 30 ms | 0,95 s | 1,61 s |
| `/en/` | 1 | 99 | 100 | 100 | 1,77 s | 0,000 | 0 ms | 1,53 s | 1,70 s |
| `/en/` | 2 | 99 | 100 | 100 | 2,06 s | 0,000 | 47 ms | 1,48 s | 1,63 s |
| `/de/` | 1 | 99 | 100 | 100 | 1,57 s | 0,000 | 110 ms | 0,97 s | 1,79 s |
| `/de/` | 2 | 98 | 100 | 100 | 2,08 s | 0,000 | 82 ms | 1,54 s | 1,88 s |
| `/sledovani-portfolia-trading-212/` | 1 | 100 | 100 | 100 | 0,94 s | 0,000 | 28 ms | 0,94 s | 1,23 s |
| `/sledovani-portfolia-trading-212/` | 2 | 100 | 100 | 100 | 0,94 s | 0,000 | 0 ms | 0,94 s | 1,13 s |
| `/en/trading-212-portfolio-tracker/` | 1 | 100 | 100 | 100 | 0,93 s | 0,000 | 0 ms | 0,93 s | 1,04 s |
| `/en/trading-212-portfolio-tracker/` | 2 | 100 | 100 | 100 | 0,94 s | 0,000 | 0 ms | 0,94 s | 1,05 s |
| `/kalkulacky/xirr/` | 1 | 100 | 100 | 100 | 0,99 s | 0,000 | 0 ms | 0,99 s | 1,30 s |
| `/kalkulacky/xirr/` | 2 | 98 | 100 | 100 | 1,59 s | 0,000 | 142 ms | 1,59 s | 1,61 s |

Rozptyl mezi dvěma běhy: Performance se liší o 0 až 2 body, LCP u landingů o
0,1 až 0,5 s, u kalkulačky o 0,6 s (druhý běh měl pomalejší start). To je
běžné kolísání laboratorních měření, závěr („nad 90, LCP pod 2,5 s, CLS 0“)
se mezi běhy nemění. Žádný běh nehlásil varování Lighthouse.

Tři vybrané obsahové stránky jsou skutečné cesty z registru
(`frontend/src/seo/pages/index.js`) a všechny odpověděly 200: český návod
(`/sledovani-portfolia-trading-212/`), anglická stránka
(`/en/trading-212-portfolio-tracker/`) a kalkulačka (`/kalkulacky/xirr/`).

## Kontrola hlaviček (`curl -sI`)

„Cache“ je hlavička `Cache-Control`. „Robots“ je `X-Robots-Tag`. Prázdné pole
znamená, že hlavička nebyla poslána. Dlouhé přihlašovací odkazy Cloudflare
Access jsou zkrácené (obsahují podepsaný token, do dokumentu nepatří).

| URL | Stav | Content-Type | Cache | Robots | Location |
|---|---|---|---|---|---|
| `https://portfyl.com/robots.txt` | 200 | text/plain; charset=utf-8 | max-age=14400 | | |
| `https://portfyl.com/sitemap.xml` | 200 | text/xml; charset=utf-8 | no-cache | | |
| `https://portfyl.com/` | 200 | text/html; charset=utf-8 | no-cache | | |
| `https://portfyl.com/en/` | 200 | text/html; charset=utf-8 | no-cache | | |
| `https://portfyl.com/de/` | 200 | text/html; charset=utf-8 | no-cache | | |
| `/sledovani-portfolia-trading-212/` (obsah) | 200 | text/html; charset=utf-8 | no-cache | | |
| `/en/trading-212-portfolio-tracker/` (obsah) | 200 | text/html; charset=utf-8 | no-cache | | |
| `/kalkulacky/xirr/` (obsah) | 200 | text/html; charset=utf-8 | no-cache | | |
| `/tohle-neexistuje-xyz` | **404** | text/html; charset=utf-8 | no-cache | `noindex, nofollow` | |
| `/llms.txt` | **404** | text/html; charset=utf-8 | no-cache | `noindex, nofollow` | |
| `http://portfyl.com/` | **301** | text/html; charset=UTF-8 | | | `https://portfyl.com/` |
| `https://www.portfyl.com/` | **301** | text/html; charset=UTF-8 | | | `https://portfyl.com/` |
| `http://www.portfyl.com/` | **301** | text/html; charset=UTF-8 | | | `https://portfyl.com/` |
| `https://portfyl.com/en` | **301** | text/html | | | `/en/` |
| `https://portfyl.com/sledovani-dividend` (bez `/`) | **301** | text/html | | | `/sledovani-dividend/` |
| `https://portfyl.com/demo` | **301** | | | | `/` |
| `https://portfyl.com/terms` | 200 | text/html; charset=utf-8 | no-cache | `noindex, nofollow` | |
| `https://portfyl.com/dashboard` | 302 | text/html; charset=UTF-8 | private, no-store | | přihlášení Cloudflare Access |
| `https://app.portfyl.com/` | 302 | text/html; charset=UTF-8 | private, no-store | | přihlášení Cloudflare Access |

Obsahová stránka `/sledovani-portfolia-trading-212/` nemá `<meta name="robots">`
a její `canonical` ukazuje sama na sebe. Statický soubor
`/assets/index-*.js` má `Cache-Control: public, max-age=31536000, immutable`
a je komprimovaný (`content-encoding: br`).

Porovnání s pravidly plánu (S3 a sekce 4b):

| Pravidlo z plánu | Výsledek |
|---|---|
| Neznámá cesta vrací skutečné 404 | **splněno** (404, ne měkké 404 jako 2026-11-22) |
| `noindex` jen na neveřejných stránkách | **splněno**: veřejné stránky ho nemají, `noindex` je na 404, `/terms` (návrh pro právníka) a ostatních neveřejných cestách |
| `robots.txt` a `sitemap.xml` jsou skutečné soubory | **splněno**: 200 a správný typ obsahu, ne HTML stránka aplikace |
| `http` a `www` přesměrovat 301 na `https://portfyl.com/` | **splněno** (dříve `http://portfyl.com/` odpovídalo 200 bez přesměrování) |
| `/en` a `/slug` bez lomítka 301 na verzi s lomítkem | **splněno** |
| Soukromé cesty nejsou veřejně čitelné | **splněno** (`/dashboard`, `app.` jdou přes Cloudflare Access) |

`robots.txt` má stejnou stavbu jako 2026-11-22: blok spravovaný Cloudflare
(mezi `BEGIN` a `END Cloudflare Managed Content`, s mnoha trénovacími boty),
pak vlastní skupina trénovacích botů s `Disallow: /`, pak vlastní `User-agent: *`
s `Disallow` pro `/api/`, `/dashboard`, `/login`, `/register`, `/onboarding`,
`/settings` a řádek `Sitemap: https://portfyl.com/sitemap.xml`. Velikost je teď
2 676 B (dřív 3 057 B), takže se zřejmě změnil seznam botů v bloku Cloudflare
(proč, **nebylo ověřeno**). Googlebot, Bingbot a SeznamBot nejsou zakázané.

## Sitemapa

- Živý `https://portfyl.com/sitemap.xml`: **38** záznamů `<loc>`
  (38 záznamů `<url>`, žádný duplicitní).
- Registr: **35** stránek v `frontend/src/seo/pages/index.js` (spočítáno ručně
  z importů i z `CONTENT_PAGES`, shodně) + **3** landingy (`/`, `/en/`, `/de/`)
  = **38**.
- Porovnání: **chybějící v sitemapě: žádná**, **URL v sitemapě, které nejsou
  v registru: žádná**.
- Žádná registrovaná stránka nemá `noindex`, takže v sitemapě správně nechybí
  žádná z tohoto důvodu. V sitemapě se nevyskytuje slovo `noindex`.
- Kontrola 200: **všech 38 URL** ze sitemapy odpovídá 200 (nejen tři ukázky).
- Landingy mají `lastmod` 2026-12-13, obsahové stránky 2026-11-28 až 2026-12-04.
  Landingy mají vzájemné hreflang (cs, en, de, `x-default` na `/en/`).

Rozpad registru: 6 českých stránek o funkcích a brokerovi a 6 jejich anglických sourozenců, metodika a vysvětlení TWR vs. XIRR (2 české, 2 anglické), 7 českých kalkulaček (včetně rozcestníku) a 4 anglické, 8 stránek nápovědy (7 článků a rozcestník).

## Porovnání s 2026-11-22

| Věc | 2026-11-22 | 2026-12-14 |
|---|---|---|
| Performance skóre | **neměřeno** | 98 až 100 na všech 6 stránkách |
| SEO skóre | 100 na 3 landingách | 100 na všech 6 stránkách |
| Accessibility | 95 (`/`), 99 (`/en/`, `/de/`) | 100 na všech 6 stránkách |
| CLS | 0,00 / 0,16 / 0,11 (stopa DevTools) | 0,000 všude (Lighthouse) |
| LCP | 0,78 / 0,86 / 0,80 s (stopa DevTools) | 1,6 až 2,1 s na landingách, 0,9 až 1,6 s na obsahových stránkách |
| Neznámá cesta | 200 + `noindex` (měkké 404) | 404 + `noindex` |
| `http://portfyl.com/` | 200 bez přesměrování | 301 na `https://portfyl.com/` |
| `www` | nezkoumáno | 301 na `https://portfyl.com/` |
| `/llms.txt` | 200, HTML stránka aplikace | 404 |
| URL v sitemapě | 3 | 38 |
| Obsahové stránky | žádné | 35 registrovaných, všechny 200 |

Pozor na dvě věci při porovnávání:

- **LCP není srovnatelné.** Listopadové hodnoty jsou ze stopy DevTools (Fast 4G,
  4x zpomalení procesoru, jiný způsob počítání), dnešní z Lighthouse se
  simulovaným pomalým 4G. Dnešní LCP je vyšší hlavně proto, že Lighthouse
  simuluje pomalejší síť. Stejnou metodou se dřív neměřilo, takže „zhoršení“
  to není.
- **Accessibility 100 na `/` je lepší než 95.** V listopadu bránil kontrast
  cookie lišty a pořadí nadpisů `<h4>`. V dnešním běhu žádná z těchto chyb
  nevyšla. Jestli se lišta v headless Chrome vůbec zobrazila, **nebylo
  ověřeno**, takže kontrast lišty tímto měřením potvrzený není.

## Co z toho plyne

**Pod cílem není nic.** Cíl „Performance >= 90 a SEO 100 na každé veřejné
stránce“ platí pro 6 ze 38 stránek, které jsme měřili. Zbylých 32 obsahových
stránek se stejným rozložením (společná komponenta `ContentPage`) jsme
neměřili, ale tři vzorky z nich dopadly na 98 až 100, takže se od nich dá
čekat totéž. **Je to odhad, ne měření.**

Nejpomalejší jsou landingy (`/`, `/en/`, `/de/`) s LCP 1,6 až 2,1 s a Speed
Indexem 1,6 až 1,9 s. Pořád v zeleném, ale tam je rezerva. Co ukazuje seznam
návrhů Lighthouse (jen jako nápověda, nic se neměnilo):

- **Největší prvek na landingách je obrázek** (`<img>`, hlavní obrázek
  `/landing/performance-live-20260911.webp`, asi 20 KB). Rozpad LCP na `/`:
  první bajt 168 ms, zpoždění začátku načítání 57 ms, samotné stažení 380 ms,
  **zpoždění vykreslení 375 ms**. Poslední položka (vykreslení až po
  stažení) a „image delivery“ (úspora asi 12 KiB) jsou nejpravděpodobnější místo
  pro zlepšení.
- **Styly blokující vykreslení**: `index-*.css` se podle Lighthouse odhadem
  zdržuje o 20 až 150 ms. Skript `theme-init.js` je záměrně načítaný hned,
  protože brání bliknutí motivu a skákání lišty jazyka.
- **Nevyužitý JavaScript** asi 20 až 21 KiB v `index-*.js` a **nevyužité CSS**
  asi 13 KiB. Odhadovaná úspora času je malá (kolem 150 ms u JS na landingách).
- **Mezipaměť**: `/theme-init.js`, `/portfyl-mark.svg` a obrázek `.webp` mají jen
  `max-age=14400` (4 h), ne `immutable` jako soubory v `/assets`. Lighthouse
  je označuje u opakované návštěvy (úspora asi 15 KiB). Na první návštěvu to
  vliv nemá a skóre to nesnižuje.
- Doba odpovědi serveru na hlavní dokument je 110 až 170 ms (HTML se na hraně
  Cloudflare nekešuje, `cf-cache-status: DYNAMIC`, hlavička `no-cache`). Není to
  problém, jen to vysvětluje, proč LCP nejde pod asi 0,9 s.

Obsahové stránky a kalkulačka jsou rychlé a nepotřebují nic. Kalkulačka
`/kalkulacky/xirr/` měla jednou TBT 142 ms a Performance 98, což je ještě v
„dobré“ (hranice 200 ms), ale je to nejvíc ze všech obsahových stránek. Kdyby se
to opakovalo, souvisí to s jejím interaktivním kódem.

Staré návrhy z listopadu (CLS na `/en/` a `/de/`, kontrast lišty, pořadí `<h4>`)
tady nevyšly, takže se zdají vyřešené (CLS opravené v 4f6e38e a znovu změřené
na 0). Kontrast cookie lišty je výjimka, viz výše.

## Co zapsat dál

1. **Plán SEO, sekce 4b, řádek S0:** doplnit, že Performance se změřilo
   2026-12-14 (98 až 100 na 6 stránkách) a že cíl sekce 6 je na těchto
   stránkách splněný. Odkaz na tento dokument.
2. **S1 zůstává otevřené** a je teď nejdůležitější: bez Search Console (Google),
   Bing Webmaster a odeslání sitemapy se 38 URL nevíme, kolik jich je skutečně
   indexovaných. Laboratorní skóre indexaci nenahradí. Po zapojení sledovat
   Core Web Vitals ze skutečných uživatelů.
3. **Měřit znovu** po každé změně landingu, dalším větším balíčku skriptů nebo
   po přidání většího obrázku. Praktický prahový signál: Performance pod 90,
   LCP nad 2,5 s, CLS nad 0,1. Opakovat 2 až 3x, jeden běh nestačí.
4. **Rozšířit vzorek** na všech 38 URL jedním skriptem (zatím jen 6), až se bude
   dělat další SEO vlna. Nic z toho se nemuselo dělat teď.
5. **Neověřeno a zůstává otevřené:**
   - kontrast textu na cookie liště (headless měření ho nemuselo zachytit),
   - proč se zmenšil `robots.txt` (2 676 B místo 3 057 B),
   - skutečné chování Googlebota a SeznamBota z ověřených IP adres,
   - stav indexace v Googlu (bez Search Console).
6. Do `CHECK.md` (sekce 9) lze přidat jednu položku „Lighthouse mobil >= 90“ s
   postupem z části „Jak se měřilo“, pokud ji tam majitel chce mít jako opakovanou
   kontrolu před spuštěním. Tady se `CHECK.md` nechalo beze změny.

## Related

- [[Deploy and operations]]
- [[operations/2026-11-22-seo-baseline]]
- [[superpowers/plans/2026-11-09-portfyl-seo]]
