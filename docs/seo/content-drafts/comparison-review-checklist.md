# Kontrolní seznam srovnávacích stránek (SEO plán S12)

Stav: stránky jsou technicky hotové a zaregistrované na větvi worktree-agent-a37255e6e5c70b00e, **do `main` je nemergovat, dokud vlastník neprojde tento seznam**. Údaje o konkurentech jsou čtené 2026-12-14 z oficiálních stránek (předchozí čtení 2026-11-30). Tvrzení lze zaškrtnout ve sloupci OK.

Jak číst „Jistota": **vysoká** = jasné znění na oficiální stránce, čteno dvakrát nebo potvrzeno z více míst. **střední** = tabulka, souhrn nástroje nebo starší článek. **nízká** = zdroje si odporují nebo je zdroj zastaralý. Důležité: nástroj pro čtení webu vrací souhrn textu, ne surové HTML, takže u čísel a doslovných znění stojí za to otevřít stránku očima.

Texty: `frontend/src/pages/content/bodies/porovnani-portfyl-vs-snowball-analytics.jsx`, `...-sharesight.jsx`, `...-parqet.jsx`, `alternativy-ke-snowball-analytics.jsx`. Metadata: `frontend/src/seo/pages/<stejné jméno>.js` (`lastmod` 2026-12-14).

## 1. Co se změnilo od 2026-11-30

| Konkurent | Změna | Dopad na text |
|---|---|---|
| Snowball | Banner Black Friday zmizel. Roční ceny nyní 79,99 / 149,99 / 249,99 USD (Starter / Investor / Expert). Měsíční ceny jsou na stránce ceníku nečitelné (zobrazí se „0 / month"), proto je text neuvádí. | Přidány roční ceny. |
| Snowball | Bezplatný plán: srovnání s benchmarkem „jen indexové fondy" (dřív „Limited Benchmarking"), 1 vlastní pozice, 1 watchlist. Napojení brokera od plánu Starter, libovolné aktivum jako benchmark od Investor. | Text upřesněn. |
| Snowball | Export pozic a transakcí do CSV je podle ceníku ve všech plánech včetně Free (dřív „střední jistota"). | V tabulce. |
| Snowball | Seznam změn: žádný záznam po 30. 11. 2026. Stránka nápovědy pro XTB upravena 23. 11. 2026. Stránka nápovědy pro IBKR je z roku 2024 (rozpor se seznamem změn trvá). IRR a TWR potvrzeny nápovědou (/xirr/, /twr-time-weighted-rate-of-return/). | Upřesněno. |
| Snowball | 14 denní zkouška bez karty: v době zkoušky lze přidat jen 2 portfolia. | Přidáno. |
| Sharesight | Ceny a limity beze změny. „Přes 200 brokerů" je ze článku z července 2023; úvodní stránka dnes říká „stovky brokerů a aplikací". | Počet brokerů přeformulován. |
| Sharesight | Tvrzení o dostupnosti benchmarku (Starter a výš) potvrzeno stránkou upravenou 26. 11. 2026. Daňové reporty jsou podle FAQ součástí všech placených plánů. Aplikace pro iOS a Android potvrzena nápovědou. | Přidán řádek Aplikace. |
| Parqet | Ceny beze změny. Nové záznamy v seznamu změn 4. a 11. 12. 2026 (bez vlivu na srovnání). Rozpor Autosync IBKR (seznam změn: beta, stránka Autosync: „Soon") trvá. Rozpor DEGIRO (nápověda z 23. 10. 2026: jen PDF; seznam změn: CSV, české exporty 29. 5. 2026, Autosync beta 6. 11. 2026) trvá. | Rozpory popsány v textu s daty. |
| Parqet | Plán Basic: TTWROR u portfolia a pozic je vidět i zdarma, graf TTWROR od Plus. Původní věta o „výchozím výnosu z investovaného kapitálu" nebyla na stránkách doložena a byla odstraněna. | Metodika přepsána. |
| Parqet | Export CSV: jediný zdroj je článek z února 2022. Aktuální stránka o podmínkách neexistuje. | V textu označeno jako starší zdroj. |
| getquin | Nově ověřeno z nápovědy help.getquin.com: v kolekci „Portfolio Import" jsou Trading212 (přes klíč API), Interactive Brokers a Degiro. XTB a eToro tam nejsou. Soubor (PDF, CSV, Excel) lze nahrát přes jejich import. | V alternativách aktualizováno (dřív „nenašli jsme"). |
| getquin | Rozpor ceník (ceny bez daní) vs. podmínky (ceny včetně DPH) trvá. Benchmark a TTWROR jsou podle stránky dividendového přehledu v Premium. Jazyky webu EN, DE, ES, IT, PT. | Beze změny v textu až na Premium. |

## 2. Tvrzení o konkurentech

Datum čtení u všech: **2026-12-14**, pokud není uvedeno jinak.

### 2.1 Snowball Analytics (stránka `porovnani-portfyl-vs-snowball-analytics`, zčásti i alternativy)

| OK | Tvrzení | Stránka | Oficiální URL | Jistota |
|---|---|---|---|---|
| [ ] | Free: 1 portfolio, 10 pozic, bez napojení brokera, dividendový kalendář | srovnání, alternativy | https://snowball-analytics.com/pricing | střední (tabulka čtená nástrojem; čteno dvakrát) |
| [ ] | Free: benchmark jen s indexovými fondy; libovolné aktivum od plánu Investor | srovnání, alternativy | https://snowball-analytics.com/pricing | střední |
| [ ] | Roční ceny Starter 79,99, Investor 149,99, Expert 249,99 USD; ceny v USD; DPH se nezmiňuje | srovnání | https://snowball-analytics.com/pricing | vysoká (čteno dvakrát, ověřeno i vlastním čtením) |
| [ ] | Měsíční ceny nejsou na ceníku čitelné (jiné stránky ukazují 7,99 / 14,99 / 24,99 USD, ale ve vyhledávači se objevila i jiná hodnota, proto v textu nejsou) | srovnání | https://snowball-analytics.com/pricing, /portfolio-tracker | nízká, záměrně v textu není |
| [ ] | 14 dní zdarma bez karty u placených plánů, v době zkoušky jen 2 portfolia | srovnání | https://snowball-analytics.com/pricing | vysoká |
| [ ] | Export pozic a transakcí do CSV ve všech plánech | srovnání | https://snowball-analytics.com/pricing | střední |
| [ ] | Trading 212 jen import CSV, žádné napojení v nápovědě | srovnání, alternativy | https://help.snowball-analytics.com/import-trading212/ | vysoká (nápověda z roku 2022, upravena 2024; úvodní stránky Trading 212 mezi napojenými neuvádějí, ale seznam napojených není veřejný) |
| [ ] | Automatické napojení přes Plaid, Yodlee a SnapTrade, přes 1 000 brokerů | srovnání | https://snowball-analytics.com/, /portfolio-tracker | vysoká |
| [ ] | IBKR: nativní automatická integrace (seznam změn 20. 1. 2026); nápověda (z roku 2024) popisuje ruční import | srovnání, alternativy | https://help.snowball-analytics.com/changelog/, /import-ibkr/ | střední (zdroje si odporují, text uvádí obojí) |
| [ ] | XTB: import Excel reportu; nový formát reportu (seznam změn 25. 5. 2026) | srovnání, alternativy | https://help.snowball-analytics.com/import-xtb/, /changelog/ | vysoká |
| [ ] | DEGIRO: nápověda popisuje ruční import CSV | srovnání, alternativy | https://help.snowball-analytics.com/import-degiro/ | střední (stránka z roku 2024) |
| [ ] | IRR (XIRR) a TWR; TWR označen beta 21. 5. 2025, záznam o ukončení bety nenalezen | srovnání, alternativy | https://help.snowball-analytics.com/xirr/, /twr-time-weighted-rate-of-return/, /changelog/ | střední |
| [ ] | Rozložení podle sektorů, odvětví, zemí a tříd aktiv; pohled skrz ETF; rebalancování | srovnání | https://snowball-analytics.com/portfolio-tracker | střední (souhrn) |
| [ ] | Jazyky: angličtina; 30. 11. 2026 přibyly DE, PT-BR a ES; češtinu jsme nenašli (seznam jazyků nikde není) | srovnání, alternativy | https://help.snowball-analytics.com/changelog/ | střední (absence není důkaz) |
| [ ] | Seznam měn ani CZK jsme nenašli (homepage „25+", jiné stránky „30+") | srovnání | https://snowball-analytics.com/ | střední (v textu jen „nenašli jsme") |
| [ ] | Daňový report jsme nenašli | srovnání, alternativy | https://help.snowball-analytics.com/features/ | střední (absence) |
| [ ] | Lyon, rok 2021, mobilní aplikace od roku 2024 | srovnání | https://snowball-analytics.com/about | střední |
| [ ] | Dividendový kalendář i ve Free | srovnání | https://snowball-analytics.com/pricing | střední |

### 2.2 Sharesight (stránka `porovnani-portfyl-vs-sharesight`, zčásti alternativy)

| OK | Tvrzení | Stránka | Oficiální URL | Jistota |
|---|---|---|---|---|
| [ ] | Ceny v EUR včetně DPH: Starter 7 / 9,33, Standard 17 / 22,67, Premium 23 / 30,67 (roční / měsíční platba) | srovnání, alternativy | https://www.sharesight.com/eu/pricing/ | vysoká (čteno třikrát) |
| [ ] | Free 1 portfolio a 10 pozic včetně uzavřených; Starter 30 pozic, 1 portfolio; Standard 4 portfolia; Premium 10 | srovnání | https://www.sharesight.com/eu/pricing/ | vysoká |
| [ ] | Zkušební doba není na stránce s cenami | srovnání | https://www.sharesight.com/eu/pricing/ | střední (absence) |
| [ ] | Trading 212: SnapTrade, denní import, jen nákupy a prodeje, krátké prodeje ne; CSV; limit exportu T212 na rok | srovnání | https://www.sharesight.com/partners/trading-212/ | vysoká |
| [ ] | IBKR: nové obchody dvakrát denně, historie Flex Query CSV | srovnání | https://www.sharesight.com/partners/interactive-brokers/ | vysoká |
| [ ] | DEGIRO: CSV a e-maily s potvrzením; XTB: CSV | srovnání | https://www.sharesight.com/partners/degiro/, /xtb/ | vysoká / střední (XTB stránka je stručná) |
| [ ] | „Stovky brokerů a aplikací" (úvodní stránka); „přes 200 brokerů" (článek z července 2023) | srovnání | https://www.sharesight.com/eu/, https://www.sharesight.com/blog/supported-brokers-global/ | střední |
| [ ] | Benchmark od plánu Starter (stránka z 26. 11. 2026) | srovnání, alternativy | https://help.sharesight.com/benchmarking/ | vysoká |
| [ ] | Peněžně vážený výnos, varianta Modified Dietz; TWR jen zmíněn jako jiná metoda | srovnání | https://help.sharesight.com/performance_calculation_method/ | vysoká |
| [ ] | Dividendy ze 700 000 papírů, odhad až 3 roky; Future Income od plánu Standard | srovnání | https://www.sharesight.com/dividend-tracker/, https://www.sharesight.com/eu/pricing/ | vysoká / střední |
| [ ] | Přes 100 měn včetně CZK; CZK jako základní měnu portfolia jsme neověřili | srovnání, alternativy | https://help.sharesight.com/supported-fx-currencies/ | vysoká / neověřeno |
| [ ] | Report kapitálových zisků jen pro AU a CA daňové rezidentství; daňové reporty ve všech placených plánech | srovnání, alternativy | https://help.sharesight.com/eu/capital_gains/ | vysoká |
| [ ] | Export reportů do tabulky, PDF, Google Drive | srovnání | https://help.sharesight.com/exporting-a-report/ | vysoká |
| [ ] | Přes 200 tisíc aktivních investorů, časová osa od 2006 | srovnání | https://www.sharesight.com/about-us/ | vysoká |
| [ ] | Aplikace pro iOS a Android | srovnání | https://help.sharesight.com/how-to-access-sharesight-on-a-mobile-device/ | střední (starší výpis hovořil o Androidu jako „připravujeme") |
| [ ] | Seznam jazyků rozhraní nenalezen | srovnání, alternativy | oficiální stránky bez seznamu jazyků | střední (absence) |

### 2.3 Parqet (stránka `porovnani-portfyl-vs-parqet`, zčásti alternativy)

| OK | Tvrzení | Stránka | Oficiální URL | Jistota |
|---|---|---|---|---|
| [ ] | Basic 0, Plus 11,99 EUR/měs., Investor 29,99 EUR/měs.; 14 dní zdarma u Plus a Investor; sleva při ročním placení („3 měsíce zdarma", „1 měsíc zdarma"); DPH stránka neuvádí | srovnání, alternativy | https://parqet.com/en/pricing | vysoká |
| [ ] | Limity: Basic 1 portfolio, 2 napojení, neomezené cenné papíry, 5 ostatních aktiv; Plus 5 / 5; Investor 20 / 20 | srovnání | https://parqet.com/en/pricing | střední (tabulka) |
| [ ] | „Přes 50" brokerů (údaje z října 2026) | srovnání | https://parqet.com/en/press, /autosync | střední |
| [ ] | Trading 212: import CSV | srovnání | https://faq.parqet.com/en/articles/765626-trading-212-csv-import | střední |
| [ ] | IBKR: Flex CSV; Autosync beta (seznam změn 2. 10. 2026) vs. „Soon" na stránce Autosync | srovnání, alternativy | https://parqet.com/en/changelog, https://parqet.com/en/autosync | střední (zdroje si odporují, text uvádí obojí) |
| [ ] | DEGIRO: nápověda 23. 10. 2026 jen PDF; seznam změn CSV, české exporty (29. 5. 2026), Autosync beta (6. 11. 2026) | srovnání, alternativy | https://faq.parqet.com/en/articles/871912-degiro-pdf-import, https://parqet.com/en/changelog | nízká až střední (rozpor, text uvádí obojí) |
| [ ] | XTB jsme nenašli | srovnání, alternativy | prohledáno parqet.com a faq.parqet.com | střední (absence není důkaz) |
| [ ] | Autosync: Trade Republic, Scalable, ING, comdirect, Consorsbank, finanzen.net ZERO; část jen v mobilní aplikaci; dostupné všem | srovnání | https://parqet.com/en/autosync | střední |
| [ ] | Srovnání výkonnosti od Plus, libovolný benchmark vč. vlastního portfolia | srovnání | https://parqet.com/en/performance-comparison | střední |
| [ ] | TTWROR graf od Plus; v Basic je TTWROR vidět u portfolia a pozic | srovnání | https://faq.parqet.com/en/articles/650587-return-vs-ttwror | střední |
| [ ] | Dividendový kalendář: Basic 3 měsíce oznámených, Plus a Investor do konce příštího roku; dividendová data k 35 000+ akcií a ETF | srovnání | https://faq.parqet.com/en/articles/870896-dividend-calendar-see-upcoming-dividends-and-sync-them-with-your-calendar, https://parqet.com/en/dividend-tracker | střední |
| [ ] | X-Ray (země a sektory skrz ETF) od Plus | srovnání, alternativy | https://parqet.com/en/x-ray | střední |
| [ ] | Jazyky webu DE, EN, DA, ES, FR, IT, PL, PT; čeština není | srovnání, alternativy | https://faq.parqet.com/de/articles/650610-wie-kann-ich-die-sprache-andern | střední (FAQ může být zastaralé; mobilní aplikace od 27. 11. 2026 přidala další jazyky) |
| [ ] | Aplikace pro iOS a Android | srovnání, alternativy | https://parqet.com/en/app | vysoká |
| [ ] | „40+" měn; CZK jsme nenašli | srovnání | https://parqet.com/en/pricing | střední |
| [ ] | Přehled srážkové daně po letech a zemích (Plus a Investor) | srovnání | https://parqet.com/en/blog/tax-dashboard (2024) | střední |
| [ ] | Export CSV aktivit (podle článku z roku 2022 jen Plus a Investor) | srovnání | https://parqet.com/en/blog/export | nízká (starý článek, v textu tak označeno) |
| [ ] | Přes 400 000 uživatelů, přes 18 mld. EUR sledovaných aktiv (říjen 2026), Hamburk | srovnání | https://parqet.com/en/press | střední |

### 2.4 getquin (jen stránka `alternativy-ke-snowball-analytics`)

| OK | Tvrzení | Stránka | Oficiální URL | Jistota |
|---|---|---|---|---|
| [ ] | Free, Premium 89,99 EUR/rok, Wealth 149,99 EUR/rok; „ceny bez daní"; Free neomezená napojení bank a brokerů | alternativy | https://www.getquin.com/pricing/ | vysoká |
| [ ] | Podmínky: ceny včetně DPH (rozpor s ceníkem) | alternativy | https://www.getquin.com/general-terms-and-conditions/ | střední |
| [ ] | V nápovědě jsou Trading212 (klíč API), Interactive Brokers a Degiro; XTB a eToro ne; soubor PDF/CSV/Excel nahrát lze | alternativy | https://help.getquin.com/en/collections/3753931-1-portfolio-import | střední (seznam čten jednou; data článků jsou z října 2026) |
| [ ] | Open Banking jen pro podporované brokery, ruční import pro všechny | alternativy | https://www.getquin.com/portfolio-tracker/ | vysoká |
| [ ] | Dividendový přehled zdarma; Premium přidává delší prognózy, TTWROR a benchmark | alternativy | https://www.getquin.com/dividend-tracker/ | vysoká |
| [ ] | IRR a TTWROR; srovnání s benchmarky | alternativy | https://www.getquin.com/portfolio-performance/ | vysoká |
| [ ] | Aplikace pro iOS a Android; servery v Německu a Evropě; přes 500 tisíc uživatelů, Berlín, rok 2020 | alternativy | https://www.getquin.com/portfolio-tracker/, /security/, /about-us/, /imprint/ | vysoká |
| [ ] | Jazyky webu EN, DE, ES, IT, PT | alternativy | https://www.getquin.com/portfolio-analysis/ | střední |

## 3. Tvrzení o Portfylu (ověřeno proti kódu v tomto worktree)

| OK | Tvrzení | Zdroj v repozitáři | Poznámka |
|---|---|---|---|
| [ ] | Free: 1 portfolio, neomezené pozice a transakce, 0 napojení brokera; Investor 5 portfolií a 2 napojení; Pro 15 a 5 | `backend/plans.py` (`plan_limits`) | ověřeno |
| [ ] | Napojení brokera (API) a analýza jen v placených plánech; CSV import ve všech | `backend/plans.py` (`MINIMUM_PLAN`) | ověřeno |
| [ ] | Plánované ceny 5,99 EUR a 9,99 EUR měsíčně včetně DPH, nezávazné; platby jsou vypnuté, veřejná stránka říká „uzavřená beta" | `frontend/src/lib/planPrices.js`, `welcomeCopy.js`, `PORTFYL_BILLING_ENABLED` | po zapnutí plateb přepsat větu „platby zatím nejsou zapnuté" na pevnou cenu |
| [ ] | Plánovaná zkušební doba 10 dní Pro bez karty | `backend/trials.py` (`DEFAULT_TRIAL_DAYS = 10`) | **neověřeno, zda je zkouška v produkci zapnutá** (potřebuje `PORTFYL_TRIAL_FINGERPRINT_KEY`), proto „plánovaně" |
| [ ] | Importy: Trading 212 (CSV a API), IBKR (Flex XML a API), eToro (API), DEGIRO (Transactions a Account CSV), XTB (XLSX), vlastní CSV | `backend/importers/formats/`, CLAUDE.md, publikovaná stránka o Trading 212 | importy IBKR, DEGIRO a XTB jsou zatím ověřené jen na syntetických vzorcích; text říká „jsou novější, zkontrolujte náhled". **Rozhodnutí vlastníka, zda to na stránce ponechat** |
| [ ] | Vlastní CSV: sloupce date, ticker, type, shares, price | publikovaná nápověda `napoveda-import-csv-nahled-a-vraceni` | ověřeno |
| [ ] | Náhled před uložením, vrácení importu do 24 hodin | stejná nápověda | ověřeno |
| [ ] | Graf srovnání s indexy S&P 500, NASDAQ 100, STOXX 50 na přehledu ve všech plánech; stránka Analýza v placených plánech | publikovaná stránka `vykonnost-portfolia-vs-benchmark` | ověřeno |
| [ ] | TWR (růst v %) ve všech plánech, roční IRR (XIRR) a stránka Analýza v placených | publikovaná stránka `twr-vs-xirr` | ověřeno |
| [ ] | Dividendy po pozicích a nadcházející data ve všech plánech; měsíční rozbor a 12 měsíců dopředu v placených | publikovaná stránka `sledovani-dividend` | ověřeno |
| [ ] | Rozložení podle sektorů, typů aktiv a měn; rozklad podle zemí jen na dashboardu v placených plánech | publikovaná stránka `rozlozeni-portfolia` | ověřeno |
| [ ] | Zobrazení v Kč, USD, EUR, GBP nebo PLN | `frontend/src/lib/displayCurrency.js` | ověřeno |
| [ ] | Export: JSON celého pracovního prostoru nebo ZIP souborů CSV (limit 10 exportů za hodinu) | `backend/routers/account.py` | ověřeno |
| [ ] | 9 jazyků aplikace včetně češtiny | `frontend/src/i18n/languages.js` | ověřeno |
| [ ] | Webová aplikace, kterou lze přidat na plochu (manifest, service worker); aplikace v App Store ani Google Play neexistuje | `frontend/public/manifest.webmanifest`, `sw.js` | část „v obchodech neexistuje" vyplývá z repozitáře (žádný nativní kód), **potvrdit vlastníkem** |
| [ ] | „Výpočty Portfylu nejsou podkladem pro daňové přiznání" (shodné s publikovanou metodikou). Tax Report ani Screener nejsou v textech zmíněny | `metodika-vypoctu.jsx` | ověřeno vyhledáním v prerenderovaném HTML |
| [ ] | Automatická synchronizace jen u Trading 212, IBKR a eToro | CLAUDE.md, publikované stránky | ověřeno |

## 4. Rozhodnutí vlastníka před mergem

1. **Právní komfort s pojmenováním konkurentů** (srovnávací reklama a obchodní značky v EU a ČR). Text je věcný, datovaný, se zdroji a nic nehodnotí; místo „lepší" používá „hodí se spíš, pokud". Doporučuje se právní přečtení, zvlášť u placené služby.
2. **Cena po zapnutí plateb.** Text je ve variantě „platby nejsou zapnuté, plánované ceny". Po `PORTFYL_BILLING_ENABLED=1` větu upravit ve všech čtyřech bodech `bodies/*.jsx` (hledat „uzavřené betě") a posunout `lastmod`.
3. **Zkušební doba 10 dní** je v textu „plánovaně". Potvrdit, zda ji produkce skutečně nabízí.
4. **Importy IBKR, DEGIRO, XTB** na syntetických vzorcích (plán, Task 0): ponechat větu „jsou novější, zkontrolujte náhled", nebo ji odstranit po ověření skutečnými exporty.
5. **Hledanost.** Značka Portfyl nemá hledanost, takže „portfyl vs X" nikdo nehledá. Cílové dotazy v metadatech jsou odhad (`targetQuery` to říká). Zvažte, zda zveřejnit nejdřív jen stránku alternativ. Po zapojení Search Console ověřit hledanost „snowball analytics alternativa", „sharesight alternativa", „parqet alternativa".
6. **getquin** nemá samostatné srovnání (jen oddíl v alternativách). Po ověření dalších podkladů lze přidat.
7. **Aktualizace.** Zkontrolovat čtvrtletně (nejbližší 2027-02-28) a při každé změně ceníku konkurenta; datum „k 14. 12. 2026" a `lastmod` měnit jen po úplném novém čtení. Konkurenti se mění i během čtení (Snowball přidal 30. 11. tři jazyky a výprodej).
8. **České nástroje** (Veverio, Trackly a další) nejsou zahrnuty: nemáme o nich ověřená data.

## Related

[[2026-11-09-portfyl-seo]] · [[Portfyl]]
