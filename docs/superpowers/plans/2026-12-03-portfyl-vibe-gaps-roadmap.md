---
plan_format: 1
title: "Portfyl: plán oprav mezer z auditu (roadmapa)"
status: in-progress
created: 2026-12-03
approved: 2026-12-04
updated: 2026-12-13
phases:
  - name: "W1 Bezpečnostní rychlé opravy (K)"
    status: done
  - name: "W2 CI a dodavatelský řetězec (K)"
    status: done
  - name: "W3 Provoz a odolnost (C + K)"
    status: in-progress
  - name: "W4 Správnost dat a výkon (K)"
    status: in-progress
  - name: "W5 Právo a compliance (P + Z)"
    status: todo
  - name: "W6 Připravenost plateb (K)"
    status: in-progress
  - name: "W7 Účet a přihlášení v UI (K)"
    status: in-progress
  - name: "W8 Frontend: vzhled, přístupnost, rychlost (K)"
    status: in-progress
  - name: "W9 SEO a okraj sítě (C + K)"
    status: in-progress
  - name: "W10 Růst a interní nástroje (K + Z)"
    status: in-progress
needs_user:
  - "W3 hotovo v kódu (55, 63/64, 66, 71, 75, 76; deploy/cloudrun.md doplněno): zbývá C-část (38-40, 45, 48, 51, 54, 68/69, 74), jmenovat zástup pro pohotovost a schválit doby reakce z docs/operations/incident-postmortem-template.md, projít čísla UNVERIFIED v docs/operations/free-tier-limits.md. Ověřit, že existuje Cloud Scheduler job portfyl-billing-reconcile (jinak /health hlásí billing_reconcile jako chybějící)."
  - "W7 a W8 sloučeno v kódu, zbývá: ručně ověřit na testovacím Firebase účtu změnu hesla a e-mailu (odkaz verifyAndChangeEmail), Firebase nastavení 16/19, MFA 17/156 vyžaduje Identity Platform; W8: 139 O nás (potřebuje ověřenou identitu provozovatele) a 117 EAA audit; zásady a souhlas doplnit o měření výkonu (web-vitals); ručně 375 px v přihlášené aplikaci."
  - "W3 (cloud konzole): zkontrolovat deletion protection na Neon projektu, nastavit zálohy mimo Neon a PITR okno (položky 38-40); rozhodnout, zda zdroj PITR nahradí záloha."
  - "W4 (nasazení): projít CHECK.md oddíl 7 (migrace 0035, backfill a kontrola shody, zapnutí denní kontroly součtů a její alert, hodinové doplňování kurzů, limity na workspace); vlny 2 a 3 přechodu na Numeric (další migrace) až po čisté kontrole shody a po výslovném souhlasu před destruktivním krokem."
  - "W5: oslovit právníka a rozhodnout Z-body (např. „jen EU“, co s USA)."
  - "W6 (Stripe test režim, CHECK.md 8.1–8.7 a 3.x): dunning a SCA (127, 128), pozastavení a refund (133), důvod zrušení (190), refund při odstoupení proti Stripe (111, 130), banner a ceník okem na 375 px a desktopu; překlad tlačítka objednávky v de/es/fr/it/nl/pl/pt zkontroluje rodilý mluvčí. Výsledky zapsat do tabulky v deploy/cloudrun.md."
  - "W9 (Cloudflare, CHECK.md 9.3–9.9): Always Use HTTPS, přesměrování www na apex, po nasazení ověřit 404 a immutable cache, veřejné /pricing bez Access až se ceník zveřejní (177)."
  - "W10 (CHECK.md oddíl 10): spustit migraci 0036 na Neonu před nasazením (10.1), nastavit PORTFYL_ADMIN_USER_IDS (10.3), schválit slib doby odpovědi, znění changelogu a roadmapy, rozhodnout opt-in u lifecycle e-mailů s právníkem a nechat překlady projít rodilými mluvčími, založit Cloud Scheduler job a zkušební běh na stagingu (10.9–10.11), doplnit zásady o zpětné vazbě a provozním přístupu administrátora. 178/179 (analytika po právní revizi) a 181 (DMARC z p=none na quarantine, vypnout přepis odkazů v Brevo) zatím čekají na tebe."
  - "Z-rozhodnutí z opravených faktů auditu: má být přepínač tarifů /api/test-plans dostupný všem uživatelům bety, dokud jsou platby vypnuté?"
---
# Portfyl: plán oprav mezer z auditu (roadmapa)

**Vstup:** [[2026-12-03-portfyl-audit-vibe-gaps]] (113 položek ❌/🟡; čísla níže
jsou čísla z auditu a z [[2026-12-03-vibe-coded-saas-gaps]]).

**Detailní plán první vlny:** [[2026-12-03-portfyl-security-quick-wins]].

Tahle roadmapa nic neimplementuje. Rozděluje všech 113 položek do
samostatných proudů práce (workstreamů), říká, kdo je udělá, v jakém pořadí
a které soubory si proudy nesmí přetahovat. Každý proud s kódem dostane
před startem vlastní detailní plán (jako první vlna).

## Kdo co dělá

| Značka | Kdo | Příklad |
|---|---|---|
| **K** | kód (Claude/Codex v samostatné větvi) | nová hlavička, test, endpoint |
| **C** | cloud konzole (zakladatel s Claudem, ruční kroky) | zálohy Neon, Sentry DSN, rozpočet GCP |
| **P** | právník nebo externí strana | revize podmínek, licence dat |
| **Z** | rozhodnutí zakladatele | „jen EU“, cena, co dělat s USA |

## Opravy v auditu (fakta zjištěná při plánování)

Audit dělali subagenti a tři věci přecenili. Plán vychází z opravených faktů:

- **36 Audit trail:** vytvoření, rotace i smazání broker připojení se do
  auditu **zapisují** (`routers/broker.py`, `ibkr.py`, `etoro.py`). Chybí jen
  záznam o exportu dat.
- **29 Nahrané soubory:** IBKR Flex importér už **odmítá** `<!DOCTYPE`/`<!ENTITY`
  (`importers/formats/ibkr_flex.py`). Chybí stejná ochrana ve
  `routers/ibkr.py` (4 místa s `ET.fromstring`) a ochrana XLSX proti zip-bombě.
- **CORS:** `https://localhost` a `capacitor://localhost` jsou **potřeba**
  (mobilní aplikace). Z cloudu se mají odstranit jen `http://localhost:5173`
  a `http://localhost:3000`.
- **33 / A4 `/api/test-plans`:** odpojení po zapnutí plateb už **má test**
  (`test_cloud_edition_with_billing_enabled_drops_the_test_plan_switch`).
  Zbývá rozhodnutí Z: má být přepínač tarifů v produkci dostupný všem
  uživatelům bety, dokud jsou platby vypnuté?

## Proudy práce

### W1 Bezpečnostní rychlé opravy (K) — vlna 1, detailní plán hotový

12 (`/docs`, `/openapi.json` v cloudu), 21 (audit exportu; stránkování viz
W4), 26 (HSTS, X-Frame-Options, Permissions-Policy), 29 (bezpečné XML,
zip-bomba), 36 (audit exportu), CORS bez localhost portů, test „každá
`/api` cesta vyžaduje přihlášení“, alerty na Stripe webhook a reconcile
(doplňuje ✅ 126 a 🟡 133).

Odloženo z W1: rate limit na `/account/export` potřebuje nové povinné env
proměnné v cloudu (`RATE_LIMIT_*`), tedy změnu deploy konfigurace → W3.

### W2 CI a dodavatelský řetězec (K) — vlna 1, v detailním plánu

3 (gitleaks), 30 (postup pro schválení nové závislosti), 31 a 80
(pip-audit, npm audit, Dependabot pro npm a GitHub Actions), 46 (audit jako
brána CI). Později ve vlně 2: 79 (`build_obsidian_architecture.py --verify`
v CI), 77 (měření duplicit, např. jscpd jen jako report), 78 (mapa
architektury už pomáhá, jen udržovat).

**Stav W2 k 2026-12-10:** hotovo. Přibyly joby `architecture-graph` (79, blokující
`--verify`) a `duplicate-code-report` (77, jscpd 4.0.5, jen report, 0,13 % duplicit).
Detail: [[2026-12-10-portfyl-w2-ci-remainder]]; ruční ověření CHECK.md 9.1, 9.2.

Pip Dependabot záměrně ne: neumí náš `uv pip compile` lock s hashi.
Zranitelnosti v Pythonu hlídá týdenní pip-audit.

### W3 Provoz a odolnost (C + K) — vlna 1 začíná hned, běží souběžně

| # | Co | Kdo |
|---|---|---|
| 38 | Zkontrolovat deletion protection na Neon projektu; produkční URL z lokálního `.env` úplně odstranit | C |
| 39 | Zálohy mimo Neon účet: denní `pg_dump` (Cloud Run Job) do GCS bucketu v jiném projektu, šifrovaný, s retencí **nejvýše 7 dní** (slib v zásadách čl. 6 a v dialogu mazání; delší retence jen po samostatném rozhodnutí o šifrování s klíčem pro každého uživatele, viz `2026-12-06-portfyl-erasure-backups.md`); záloha mimo Neon musí nést vlastní kopii `erasure_records` (nebo log výmazů mimo Neon), aby se po obnově z ní dalo smazané účty znovu vymazat | K + C |
| 40 | PITR okno ≥ 7 dní (placený Neon plán) nebo doložit, že 39 to nahrazuje | C + Z |
| 45 | Staging: druhá Cloud Run služba + Neon branch, deploy nejdřív tam | K + C |
| 48 | Rollback cvičení na čas (`gcloud run services update-traffic`) a zapsat výsledek | C |
| 49 | Vypínače bez nové revize: zatím přijmout (zdokumentovat), později tabulka nastavení | Z |
| 51 | Nastavit `SENTRY_DSN` v produkci a ověřit testovací chybou | C |
| 54 | Druhý kanál alertů (SMS/push přes Cloud Monitoring mobilní aplikaci) | C |
| 55 | `/health` doplnit o Stripe, Brevo, Firebase a Yahoo (jen stav, bez volání při každém dotazu) | K |
| 63, 64 | Rozpočet GCP s alertem na 50/90/100 %; stropy denních volání placených API (AlphaVantage, FMP, OpenFIGI) | C + K |
| 66 | Tabulka free tarifů a spotřeby (Neon CU-h, Brevo, Sentry, PostHog, Firebase) v `docs/operations/` | K |
| 68, 69 | Google Postmaster Tools pro `portfyl.com`; bounce webhook z Brevo zapisovat a přestat posílat na mrtvé adresy | C + K |
| 71 | Test výpadku poskytovatele (Yahoo/Brevo dole → aplikace funguje). **Hotovo 2026-12-13** (merge `d115a81`): `tests/test_provider_outage.py`, `tests/test_health_providers.py`. Při výpadku Yahoo vrací souhrn, pozice, analytika i transakce 200 s cenami `missing`, ruční obchod se uloží bez FX kurzu; při výpadku Brevo ověření e-mailu vrací 503 pro záložní Firebase, reset hesla 202, v logu nic tajného; `/health` zůstává 200 a poskytovatele nevolá. Mezera s mizející cenou **opravena 2026-12-13** (rozhodnutí majitele: ukazovat poslední známou cenu s časem stažení): `market_data.get_infos` drží poslední známou cenu až 24 h, stav `last_known` s `price_fetched_at`, odznak „poslední známá cena {čas}“ a řádek na dashboardu; pravidlo pro budoucího placeného poskytovatele v hubu Market data („Last known price“) | K |
| 73 | Zdroj tržních dat: navázáno na licenci 122 (W5) | Z |
| 74 | Status page (např. Better Stack / Instatus zdarma) na `status.portfyl.com` | C |
| 75, 76 | Runbooky projít „cizíma očima“ (subagent bez kontextu); šablona rozboru incidentu; pohotovost = zakladatel + zástup | K + Z |
| — | Rate limit na `/account/export` (odloženo z W1). **Kód hotový 2026-12-13** (merge `579681a`): 10 exportů za hodinu na pracovní prostor, JSON a CSV sdílí limit, 429 s hláškou v UI; ověření v produkci `CHECK.md` 4.7 | K + C |

### W4 Správnost dat a výkon (K) — vlna 3, **sám** (hotspot migrace)

| # | Co |
|---|---|
| 82 | Peníze z `Float` na `Numeric`: expand–migrate–contract ve třech vlnách (nové sloupce, dvojí zápis, přepnutí čtení, smazání starých) |
| 83 | Jedno místo pro zaokrouhlení a FX pravidla + testy |
| 84 | Testy přechodu na letní čas (dividendy a snapshoty kolem 30. 3. a 26. 10.) |
| 86 | Denní kontrola součtů (transakce vs. snapshoty vs. cash) jako job s alertem |
| 56, 57, 58 | Počítání SQL dotazů v testech (N+1), složené indexy podle reálných dotazů, stránkování ostatních seznamů; `GET /portfolio/transactions` dostane strop, ne smazání (používá ho tenancy matice) |
| 60 | Import a Yahoo volání mimo request (fronta jako backfill) |
| 43 | Měkké mazání transakcí (nebo rozšířit undo z importu) |
| 20 | Limity placených API per workspace (navazuje na 64) |
| 81 | Odstranit backend Screeneru a router `options`, pokud je nic nevolá |

**Stav W4 k 2026-12-08** (větve `feat/w4-money`, `feat/w4-checks`, `feat/w4-import`, sloučené):
- **82** vlna 1 hotova (migrace `0035_money_numeric_shadow`, dvojí zápis, backfill a `check`:
  `docs/operations/money-numeric-migration.md`); vlny 2 a 3 jen popsané (další migrace 0038, 0039; 0036 převzalo W10, 0037 C1 DB CHECK na konečná čísla).
- **83** hotovo pro `fx.py`, `cash_ledger`, `analytics._to_czk`, `routers/cash|ibkr|portfolios`,
  `allocation_targets`, `t212_sync`. Dokončeno 2026-12-09 (merge f83db87): peněžní zaokrouhlení
  v `routers/portfolio.py`, `routers/analytics.py`, `routers/market.py` a `jobs.py` jde přes
  `money.round_money` / `round_price` (92 volání; chování beze změny, pinuje ho
  `tests/test_money_rounding_presentation.py`). Procenta, poměry, počty akcií a kurzy
  zůstávají záměrně inline.
- **84** hotovo dřív (`tests/test_dst_transitions.py`, 76 testů).
- **86** hotovo za vypínačem `PORTFYL_CONSISTENCY_CHECK` (výchozí vypnuto); chybí záznam
  v `deploy/operations.json` a alert policy (CHECK.md 7.4, 7.5).
- **56** hotovo (hlídače počtu dotazů, N+1 v alokaci a v kombinovaném `get_summary` opraveno).
- **58** hotovo (`X-Total-Count`, limity, `getAllPages` ve frontendu); nezahrnuto: seznamy
  pozic Polymarketu a brokerů.
- **60** hotovo (omezený FX a OpenFIGI při importu, hodinové doplnění kurzů `fx_backfill`);
  ruční `POST /portfolio/transactions` a cash zápisy volají FX dál bez stropu.
- **43** jen návrh (`docs/operations/transaction-soft-delete-design.md`): doporučeno nezavádět
  měkké mazání, případně druhý slot undo pro „smazat vše“.
- **20** hotovo (denní rozpočet na workspace, `docs/operations/provider-daily-caps.md`).
- **81** Screener backend odstraněn; router `options` zůstává záměrně (Pro funkce, izolační
  matice, IBKR `options_trades`).
- Opraveno při integraci: chybějící import v `market.py` a `fx_backfill` plní i stínový sloupec.

Proč sám: migrace mění `backend/alembic/versions/` a
`EXPECTED_ALEMBIC_HEAD` v `backend/database.py`. Ty smí měnit jen jeden
úkol naráz.

### W5 Právo a compliance (P + Z, kód jen tam, kde je napsáno) — start ve vlně 1, dlouhý běh

| # | Co | Kdo |
|---|---|---|
| 122 | **Licence tržních dat** pro komerční provoz (blokuje spuštění plateb) | P + Z |
| 87, 88, 106 | Revize zásad, podmínek (strop odpovědnosti) a zdůvodnění „bez DPO“ právníkem; odstranit `[[DOPLNIT]]` | P |
| 89, 118 | DIČ, plátcovství DPH, identifikace v patičce (`LandingFooter.jsx`) | Z + K |
| 92, 102 | DPA s Brevo (blokuje), Neon, Firebase; ověřit DPF / SCC | P |
| 94 | Mechanismus opětovného odsouhlasení nové verze podmínek (možná migrace → po W6, před W4) | K |
| 95 | Sloučit účel, právní základ a dobu uchování do jedné tabulky | P |
| 97, 98 | Mazání i u zpracovatelů (Stripe, Brevo, PostHog), retence `stripe_events` v `data_retention.py` | K + P |
| 101 | DPIA (finanční data, profilování ne) | P |
| 103 | Evidence žádostí subjektů a hlídání 30denní lhůty | K |
| 109 | Hlídání legislativy (čtvrtletní kontrola, kalendář) | Z |
| 115 | Rozpor „10 dní zdarma pro každý účet“ vs. odepření triálu (`welcomeCopy.js`) | K |
| 116, 117 | Posoudit Data Act; EAA audit přístupnosti a prohlášení | P + K |
| 119 | Ověřit, že faktury od Stripe/Link splňují české náležitosti | P |
| 121 | Trvalý disclaimer „není investiční rada“ v aplikaci | K |
| 123 | U log brokerů „Portfyl není spojen s …“ | K |
| 124 | Stránka s licencemi open-source knihoven (generovaná při buildu) | K |
| 125 | Rozhodnutí „jen EU/EHP“ a co s US uživateli (geoblok nebo podmínky) | Z + P |
| 131 | Důkazy pro chargeback přežijí smazání workspace (oddělená retence fakturačních záznamů) | K + P |
| 194 | Právní texty v dalších jazycích, kontrola rodilým mluvčím | P |

### W6 Připravenost plateb (K + test v Stripe test mode) — vlna 2

| # | Co |
|---|---|
| 110 | Potvrzovací e-mail o odstoupení; opravit komentář o „ztrátě práva“ (`billing.py:66-72`, `cloudrun.md`) |
| 111 | Tlačítko „Odstoupit od smlouvy“ (EU 2023/2673, povinné od 19. 6. 2026) |
| 112 | Text tlačítka objednávky „Objednat s povinností platby“ (lokalizovaně) |
| 127, 191 | Dunning: e-mail a banner v aplikaci při `past_due` |
| 128 | Ověřit SCA u obnovy v Stripe nastavení (test mode) |
| 129 | Při downgradu předem ukázat, co přejde do read-only |
| 130 | Refund při odstoupení jednou projet proti Stripe test mode, zapsat výsledek |
| 133 | Otestovat stavy `paused` a `refunded`; alerty dodá W1 |
| 134 | Ceník: doporučený plán, limity tarifů, odkaz na podmínky |
| 190 | Při rušení zjistit důvod (jedna otázka) |

**Stav W6 k 2026-12-10:** kód je hotový, většina už od 2026-12-06 (commity 6c0e231,
ec21233, 6cfabb9): 110 e-mail o odstoupení a opravený komentář, 111 endpoint
`POST /api/billing/withdraw` s náhledem a tlačítkem, 112 text tlačítka objednávky v 9
jazycích, 127 dunning e-mail jednou za epizodu `past_due` a pole `past_due` ve
`GET /api/billing/status`, 129 náhled downgradu, 133 testy `paused` a `refunded`, 134
doporučený plán a limity, 190 důvod zrušení (kód v auditu, volný text jen do Stripe, max
500 znaků), 191 banner `past_due`. Zbývá jen běh ve Stripe test režimu a ruční kontrola
(128, 130 a ověření ostatních): CHECK.md 8.1–8.7. Plány:
[[2026-12-10-portfyl-w6-billing-backend]], [[2026-12-10-portfyl-w6-billing-frontend]].
Migrace žádná, `EXPECTED_ALEMBIC_HEAD` zůstává `0035_money_numeric_shadow` (další vlny W4 jsou 0038, 0039; 0036 převzalo W10, 0037 C1 DB CHECK).

Brána před `PORTFYL_BILLING_ENABLED=1`: W6 hotové, 122 vyřešené, 87/88
zrevidované, 89/118 vyplněné, 92 (Brevo DPA) podepsané, W1 nasazené,
W3 body 39, 51, 54 hotové.

### W7 Účet a přihlášení v UI (K) — vlna 2

16 (výčet uživatelů: ověřit nastavení Firebase „email enumeration
protection“), 17 a 156 (MFA přes Firebase TOTP, znovuověření u citlivých
změn), 19 (ověřit limity Firebase na hádání hesla), 153 (změna hesla a
e-mailu v nastavení), 154 (po vypršení session návrat na původní stránku),
155 („zobrazit heslo“; passkeys později), 149 (chyby u pole,
`aria-invalid`), 150 (undo smazání transakce, navazuje na 43), 152 (ochrana
proti souběžné úpravě: `updated_at` kontrola), 187 (dialog smazání zmíní
zálohy a zpracovatele), 188 (předvolby na účtu, ne jen v localStorage), 96
a 186 (export včetně billingu, sessions a e-mailu; CSV vedle JSON).

### W8 Frontend: vzhled, přístupnost, rychlost (K) — vlna 2

139 (stránka O nás), 142 (apple-touch-icon, manifest, theme-color), 143
(`twitter:image`), 146 (404 a offline stránka), 161 a 162 (test na 375 px,
`inputMode` u čísel), 166 (textová alternativa ke grafům), 168
(`web-vitals` → vlastní `package.json` hotspot), 169 (WebP), 193 (formát
data podle jazyka, ne `en-US`), 117 (oprava nálezů z EAA auditu).
Před každou změnou platí `DESIGN.md`.

### W9 SEO a okraj sítě (C + K) — vlna 2

173 (HTTP→HTTPS a `www` přesměrování v Cloudflare, skutečná 404 místo
měkké v `spa_serving.py`), 175 (JSON-LD Offer až po spuštění plateb), 177
(`/pricing` bez Cloudflare Access). Plus `/assets` s `immutable` cache.

**Stav W9 k 2026-12-10:** kód byl hotový dřív (`is_unknown_app_path` → skutečná 404,
`ImmutableStaticFiles` pro `/assets`), doplněn test pro HEAD a ověřeno, že JSON-LD
nevydává `offers` (175, drží to `publicPages.test.js`). Zbývají jen kroky v Cloudflare
(173 přesměrování, 177 Access) a kontroly po nasazení: CHECK.md 9.3–9.9. Plán:
[[2026-12-10-portfyl-w9-seo-edge]].

### W10 Růst a interní nástroje (K + Z) — vlna 3

160 (měřit čas do první hodnoty), 178 a 179 (zapnout analytiku po
právní revizi, přidat monetizační události), 181 (DMARC z `p=none` na
`quarantine`, vypnout přepis odkazů v Brevo), 182 (nastavení e-mailových
upozornění), 183 (changelog), 184 (kontakt a doba odpovědi v aplikaci),
185 (feedback a veřejná roadmapa), 192 (lifecycle e-maily: uvítání,
nedokončený import, konec triálu), 195 (admin panel jen pro čtení:
uživatelé, tarify, joby; s auditem každého pohledu).

**Stav W10 k 2026-12-10:** kód hotový pro 160, 182, 183, 184, 185, 192 a 195; zbývá jen
ruční ověření a rozhodnutí (CHECK.md oddíl 10). 178/179 a 181 zatím nezačaté (čekají na tebe).
- **160, 195** admin panel jen pro čtení, jen cloud (`/admin`, `PORTFYL_ADMIN_USER_IDS`,
  každý pohled auditovaný, bez nové role či migrace), součástí čas do první hodnoty
  (median a p90 z vlastních dat). Po bezpečnostním review opraven (cache 60 s, rate limit,
  `statement_timeout`, shodné 404/405 jako neznámá cesta, čerstvá session do 12 h).
  Plán: [[2026-12-10-portfyl-w10-admin-panel]].
- **183, 184** stránky `/whats-new` a `/help`: [[2026-12-10-portfyl-w10-changelog-contact]].
- **182** předvolby e-mailových upozornění v Nastavení (výchozí vše vypnuto, opt-in):
  [[2026-12-10-portfyl-w10-email-preferences]].
- **185** formulář zpětné vazby (`POST /api/feedback`, jen zápis) a roadmapa na Co je nového:
  [[2026-12-10-portfyl-w10-feedback-roadmap]].
- **192** lifecycle e-maily (`welcome_tips`, `import_nudge`, `trial_ending`), vypnuté příznakem
  `PORTFYL_LIFECYCLE_EMAILS_ENABLED`, odhlášení jedním kliknutím:
  [[2026-12-10-portfyl-w10-lifecycle-emails]].
- **Schéma:** migrace `0036_w10_notifications_feedback` (3 tabulky), [[2026-12-10-portfyl-w10-schema]].
  `EXPECTED_ALEMBIC_HEAD` je nyní 0036; vlny 2 a 3 přechodu na Numeric (W4, dosud nezačaté) se
  přečíslují na 0038 a 0039 (0037 vzala migrace C1 `0037_transactions_finite_numbers`) a jejich `down_revision` míří na ni.
- Export dat (čl. 15/20) obsahuje nové tabulky, `EXPORT_SCHEMA_VERSION` = 11.

## Vlny a souběh

| Vlna | Co běží souběžně | Podmínka startu |
|---|---|---|
| 1 | W1 + W2 (8 úkolů v samostatných worktree), W3 konzolové kroky, W5 oslovení právníka | hned |
| 2 | W6, W7, W8, W9, kódové kusy W3 a W5 | W1 sloučeno do main |
| 3 | W4 (sám kvůli migracím), W10 | W6 sloučeno |

## Hotspoty (smí je měnit jen jeden úkol naráz)

| Hotspot | Vlastník | Pořadí ostatních |
|---|---|---|
| `backend/alembic/versions/`, `EXPECTED_ALEMBIC_HEAD` | W6 (pokud bude potřeba tabulka pro odstoupení) | pak W5/94, pak W4/82 |
| `backend/requirements*.txt`, `*.lock` | nikdo ve vlně 1 (bez `defusedxml` i nových balíčků) | W4/W10 podle potřeby, po jednom |
| `frontend/package.json` | W8 (`web-vitals`) | ostatní po W8 |
| `.github/workflows/ci.yml` | W2 ve vlně 2 (`--verify`) | vlna 1 přidává jen nový `security.yml` |
| `deploy/cloudrun.md` | ve vlně 1 jen úkol alertů (W1) | W3 po sloučení |
| `docs/architecture/hubs/*` | integrační úkol na konci každé vlny | — |

## Related

- Hub: [[Portfyl]] · [[Secrets and security]] · [[Deploy and operations]] · [[Billing and Stripe]]
- Audit: [[2026-12-03-portfyl-audit-vibe-gaps]] · Výzkum: [[2026-12-03-vibe-coded-saas-gaps]]
- Vlna 1: [[2026-12-03-portfyl-security-quick-wins]]
