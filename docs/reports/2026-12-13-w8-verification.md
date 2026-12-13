# W8 Frontend: ověření (úkol 10)

Datum: 2026-12-13. Ověřeno na aktuálním `main` (commit `e83f7c0`). Nic se nenasazovalo
a nic se v kódu neměnilo: ověření nenašlo žádnou chybu, kterou by bylo třeba opravit.

## Co jsem zkontroloval a kde to v kódu je

| Úkol | Stav | Důkaz |
|---|---|---|
| 1. Ikony, manifest, theme-color, twitter:image | v kódu je | `frontend/index.html:13` (apple-touch-icon), `:14` (manifest), `:15` (theme-color); `frontend/public/manifest.webmanifest` (ikony 192, 512, maskable); `frontend/src/seo/publicPages.js:160` (twitter:image) + test `publicPages.test.js:66`. Po `build:cloud` je všech pět značek v `dist/prerendered/index.html`. |
| 2. Offline stránka + minimální service worker | v kódu je | `frontend/public/offline.html`, `frontend/public/sw.js` (jen navigace, jen offline stránka v cache), registrace `frontend/src/lib/offlineFallback.js:6-18` (jen cloud + produkční build), volání `frontend/src/main.jsx:22`; hlídací test `frontend/src/offlinePage.test.js`. Backend posílá `sw.js` s `Cache-Control: no-cache` (`backend/spa_serving.py:179`), takže se aktualizuje hned. |
| 3. inputMode u číselných polí + hlídací test | v kódu je | `frontend/src/lib/inputModes.test.js` (selže u každého `<input type="number">` bez `inputMode`); pole např. v `pages/Cash.jsx`, `pages/Transactions.jsx`, `components/AllocationTargets.jsx`. Test prošel. |
| 4. Datum podle jazyka aplikace | v kódu je | `frontend/src/lib/format.js:12` (`LOCALE_BY_LANGUAGE`), `:27` (`setFormatLanguage`), `:138-161` a `:192-202` (formáty dat používají jazyk aplikace); nastavuje `frontend/src/i18n/I18nProvider.jsx:103-106`. |
| 5. Textová alternativa ke grafům | v kódu je | `frontend/src/lib/chartSummary.js` (+ test); `role="img"` s popisem v `PerformanceChart.jsx:184`, `CashBalanceChart.jsx:40`, `AllocationChart.jsx:36`, `dashboard/DividendBarsCard.jsx:122`, `stock/StockOverviewTab.jsx:27`. |
| 6. web-vitals jen po souhlasu | v kódu je | `frontend/src/analytics/webVitals.js:11` (knihovna se načte až dynamickým `import()`), `WebVitalsReporter.jsx:13` (start jen při `consent === ACCEPTED`, jen jednou), zapojeno v `frontend/src/Root.jsx:84`; událost `web_vital` s pevnými poli `eventContract.js:20` a `:109`; testy `WebVitalsReporter.test.jsx`, `eventContract.webVitals.test.js`. |
| 7. WebP na úvodní stránce | v kódu je | `frontend/src/components/landing/landingImages.js:9`, soubor `frontend/public/landing/performance-live-20260911.webp` (20 kB). |
| 8. Šířka 375 px | ověřeno znovu v prohlížeči | viz níže |

Poznámka k úkolu 7: plán mluví o čtyřech screenshotech. Dne 2026-12-06 byly tři z nich
záměrně odstraněny (ukazovaly skutečné tickery s živými cenami, a práva na tržní data
nejsou vyřešená), zůstal jen graf výkonnosti. Je to správně a nejde o chybu.

## Testy a sestavení (z `frontend/`)

| Příkaz | Výsledek |
|---|---|
| `npm test` | 240 souborů prošlo, 1 přeskočen (241); 2575 testů prošlo, 6 přeskočeno, 0 selhalo |
| `npm run test:cloud` | 241 souborů prošlo (241); 2580 testů prošlo, 0 selhalo |
| `npm run build` | v pořádku |
| `npm run build:cloud` | v pořádku, prerender vytvořil všechny veřejné stránky, `robots.txt` a `sitemap.xml` |
| `python scripts/build_obsidian_architecture.py` | bez změn, poznámky jsou aktuální |
| `python scripts/build_obsidian_architecture.py --verify` | před přidáním tohoto reportu aktuální; po přidání jsem poznámky znovu vygeneroval (13 souborů, protože report odkazuje na kód) a `--verify` je znovu v pořádku |

Konzole při testech vypisuje známé hlášky jsdom ("Not implemented: navigation to another
Document"); nejsou to chyby testů.

## Kontrola 375 px (znovu provedena)

Sestavil jsem cloud verzi, pustil ji lokálně a v okně široké 375 px změřil, zda stránka
nepřetéká do strany. Bez vodorovného přetečení (šířka obsahu = šířka okna) jsou: úvodní
stránka cs, en, de, `/terms`, kalkulačky (renta, složené úročení, XIRR), nápověda
(rozcestník i "více portfolií"). Stránky `/en/terms` a neexistující adresa vrátily jen
prázdnou skořápku aplikace (v této lokální zkoušce bez backendu se nevykreslí), takže
u nich nebylo co měřit.

## Co zbývá pro člověka

1. Přihlášená aplikace (Dashboard, Transakce, Cash, Nastavení) na 375 px: potřebuje
   backend a přihlášení, tady nešla ověřit. Nejlépe na skutečném telefonu.
2. Skutečný telefon: ikona na ploše (iOS i Android), barva horní lišty prohlížeče,
   číselná klávesnice u polí s částkou (iOS Safari i Android Chrome).
3. Offline stránka: po nasazení otevřít web, v DevTools nebo v režimu letadlo zkusit
   obnovit stránku, má se ukázat "Jste offline / You're offline".
4. Web-vitals: po nasazení a souhlasu s analytikou ověřit v PostHogu, že chodí událost
   `web_vital`, a že bez souhlasu nechodí nic.
5. Čtenář obrazovky (VoiceOver nebo NVDA) u grafů: ověřit, že popis grafu dává smysl.

Položky z bodů 1 až 5 patří do `CHECK.md` (tento úkol ho podle zadání neměnil).

## Related

- [[Portfyl]]
