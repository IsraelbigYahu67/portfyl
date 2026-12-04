# Portfyl vs. seznam „co vibe-coded SaaS chybí“: audit

**Datum:** 2026-12-03

**Jak audit vznikl:** pět Sonnet subagentů paralelně četlo kód a dokumentaci v repu. Nic nespouštěli ani neměnili. Hodnotili 195 bodů ze seznamu [[2026-12-03-vibe-coded-saas-gaps]].

**Ručně ověřené klíčové nálezy:**
- `/docs` je zapnuté (`backend/main.py:53`).
- Peníze jsou uložené jako `Float` (`backend/models.py:734-743`).
- E-mailový katalog má jen 6 typů (`backend/emails/catalog.py:29-34`).

**Stavy:**
- ✅ máme
- 🟡 částečně
- ❌ chybí
- ➖ netýká se nás
- ❓ z kódu nejde ověřit (rozhoduje nastavení v cloudu, smlouva a podobně)

Stav cloudu (GCP, Neon, Cloudflare, Stripe) nikdo živě nekontroloval. Body ❓ a část bodů 🟡 je potřeba ověřit přímo v konzolích.

## Souhrn

| Oblast | ✅ | 🟡 | ❌ | ➖ | ❓ |
|---|---|---|---|---|---|
| 1. Bezpečnost (1–36) | 21 | 12 | 0 | 3 | 0 |
| 2. Data a provoz (37–86) | 15 | 27 | 7 | 1 | 0 |
| 3+4. Právo a platby (87–136) | 16 | 24 | 7 | 0 | 3 |
| 5. UX a přístupnost (137–170) | 14 | 16 | 1 | 0 | 3 |
| 6+7. SEO, komunikace, admin (171–195) | 4 | 15 | 4 | 2 | 0 |
| **Celkem (195)** | **70** | **94** | **19** | **6** | **6** |

**Celkově:** Portfyl je výrazně nad průměrem vibe-coded aplikací. Klasické díry, které ve studiích vycházely nejčastěji, tu nejsou: klíče ve frontendu, vypnuté RLS, IDOR, falešné webhooky ani chybějící CSRF.

Slabá místa jsou tři:
- Provoz stojí na jednom člověku: zálohy, staging, alerty, pohotovost.
- Právní texty jsou zatím koncepty.
- Chybí růstové a podpůrné nástroje: lifecycle e-maily, admin panel a analytika.

---

## Priority (sloučené ze všech pěti auditů)

### A. Blokuje spuštění plateb nebo veřejné bety

| # | Co | Body | Proč |
|---|---|---|---|
| A1 | **Licence tržních dat.** Placená verze stojí na yfinance/Yahoo bez komerčních práv. | 122, 73 | Právní riziko č. 1 |
| A2 | **Právní texty jsou koncepty.** Obsahují `[[DOPLNIT]]` u DIČ a plátcovství, Brevo DPA, regionu Neonu a DPF a chybí revize právníka. Podmínky mají „NEZVEŘEJŇOVAT“. | 87, 88, 89, 92, 102 | Bez nich nelze legálně prodávat spotřebitelům |
| A3 | **Odstoupení od smlouvy.** Chybí tlačítko pro odstoupení (povinné od 19. 6. 2026) i potvrzovací e-mail. Refund nikdy neběžel proti Stripe. | 110, 111, 130 | Povinnost ze směrnice 2023/2673 |
| A4 | **`/api/test-plans`.** Dokud platí `PORTFYL_BILLING_ENABLED=0`, kdokoli si v cloudu přepne Pro sám. | 33 | Je to záměr, ale před spuštěním plateb je potřeba ověřit, že se router opravdu odpojí |
| A5 | **Zálohy.** Máme jen Neon PITR v okně 6 h a ve stejném účtu. Kopie mimo účet chybí. | 39, 40 | Omylem smazaný projekt nebo uniklý token znamená konec dat. Pravidla pro betu chtějí okno ≥ 7 dní. |

### B. Vysoké riziko, levná oprava

| # | Co | Body |
|---|---|---|
| B1 | `/docs`, `/openapi.json` a `/health` jsou veřejné na apexu i na `run.app`. Stačí v cloudu vypnout `docs_url` a `openapi_url`. | 12 |
| B2 | V CI chybí `pip-audit`, `npm audit`, `gitleaks`, Dependabot, lint i kontrola typů. | 3, 30, 31, 46, 80 |
| B3 | Sentry je v kódu, ale v produkci nejspíš nemá nastavené DSN. Alerty chodí jen na jeden e-mail. | 51, 54 |
| B4 | XLSX přes `openpyxl` nemá ochranu proti zip-bombě a XML jde přes `ElementTree` místo `defusedxml`. `/transactions` a `/account/export` nemají stránkování. | 21, 29 |
| B5 | Nic nehlídá padající Stripe webhook. Rozdíly z `billing_reconcile` se jen logují. | 126, 133 |
| B6 | V kódu chybí HSTS, X-Frame-Options a Permissions-Policy (ověřit, jestli je nastavuje Cloudflare). K 22. 11. chybělo přesměrování HTTP→HTTPS a ošetření `www`. | 26, 173 |

### C. Střední riziko, větší práce

| # | Co | Body |
|---|---|---|
| C1 | **Peníze ve `Float`** (`shares`, `price`, `amount`, `fx_to_czk`). Řádek bez kurzu se ocení dnešním kurzem. | 82, 83 |
| C2 | **Chybí staging.** Nasazuje se ručně rovnou do produkce a rollback nebyl nikdy vyzkoušen na čas. | 45, 48 |
| C3 | **Lifecycle e-maily a dunning.** Chybí uvítací e-mail, připomínka importu, konec triálu, upozornění na neúspěšnou platbu i měsíční souhrn. | 191, 192, 127 |
| C4 | **Admin a podpora.** Bez SQL nejde zjistit, proč uživatel nevidí Pro, prodloužit triál ani poslat e-mail znovu. | 195 |
| C5 | **Analytika je vypnutá.** Čeká na právní revizi a chybí události upgrade, platba a zrušení. | 178, 179 |
| C6 | **Pohotovost.** Drží ji jeden člověk, chybí status page i šablona rozboru po incidentu. | 74, 76 |
| C7 | **Strop nákladů.** Máme jen upozornění a `max-instances=5`. Chybí přehled limitů free tarifů, přestože už jednou shodily produkci. | 63, 64, 66 |

### D. UX a důvěra (před marketingem)

- **Výkon:** chybí měření Core Web Vitals (168) a cache pro `/assets` (170).
- **Chyby a sessions:**
  - Neexistuje stránka 404. Neznámá adresa vrací 200 nebo přesměruje (146, 173).
  - Po vypršení session přijde tvrdý skok na `/login` bez hlášky a bez návratu na původní stránku (154).
- **Účet:** chybí „zobrazit heslo“, změna hesla a e-mailu v nastavení a 2FA (153, 155, 156, 17).
- **Přístupnost:** grafy nemají textovou alternativu a shell má `lang="en"` (163, 166).
- **Právní drobnosti:** chybí věta „Není spojeno s brokerem…“, soupis OSS licencí a prohlášení o přístupnosti (123, 124, 117).
- **Komunikace:** chybí changelog, tlačítko pro zpětnou vazbu a stránka „O nás“ (183, 185, 139).
- **Nastavení a formáty:**
  - Jazyk, měna a motiv se ukládají jen do localStorage, ne k účtu (188).
  - Datum je natvrdo `en-US` a locale se odvozuje z měny (193).

---

## 1. Bezpečnost (1–36)

| # | Bod | Stav | Poznámka | Důkaz |
|---|---|---|---|---|
| 1 | Výchozí klíče | ✅ | Žádné; chybějící tajemství shodí start | backend/rate_limit.py:86-90, edge_trust.py:25-29 |
| 2 | Klíče ve frontendu | ✅ | Jen veřejné `VITE_*` (kontrolován lokální dist, ne produkční image) | Dockerfile:15-45 |
| 3 | Klíče v gitu | 🟡 | Historie čistá, ale CI nemá gitleaks; snapshot `.playwright-mcp` obsahuje jednorázový `oobCode` (f54d641) | .gitignore:12-13 |
| 4 | Veřejný klíč jako ochrana | ✅ | Firebase jen pro přihlášení, autorizace přes backend + RLS | tenancy.py:64-133 |
| 5 | Vypnuté RLS | ✅ | ENABLE + FORCE, hlídá test | 0002_tenant_rls.py:94-95 |
| 6 | Špatné RLS | ✅ | USING + WITH CHECK, matice Alice/Bob v CI | tests/postgres/test_alice_bob_matrix.py |
| 7 | IDOR | ✅ | Členství, UUID, filtr na workspace + RLS | tenancy.py:178-199 |
| 8 | Oprávnění jen v prohlížeči | ✅ | Všechny routery mají kontext; chybí test „401 bez cookie pro každý GET“ | routers/*.py |
| 9 | Mass assignment | ✅ | Pydantic s explicitními poli | schemas.py:7-15 |
| 10 | Obchodní logika | ✅ | `gt=0`, cenu určuje server | schemas.py:14-15, billing.py:199 |
| 11 | Díra platformy | ➖ | Vlastní Cloud Run + Neon | — |
| 12 | Interní nástroje veřejně | 🟡 | `/docs`, `/openapi.json`, `/health` veřejné | main.py:53 |
| 13 | Vlastní autentizace | ✅ | Firebase + opaque sessions (SHA-256, expirace, idle) | auth.py:55-107 |
| 14 | CSRF a cookies | ✅ | `__Host-`, HttpOnly, Secure, Lax, HMAC CSRF, test pokrytí | auth.py:38-45, test_csrf_coverage.py |
| 15 | Reset hesla | ✅ | Odkaz z `app_url`, sessions se po změně hesla zruší | auth_email.py:339-358 |
| 16 | Výčet uživatelů | 🟡 | Reset vždy 202 + min. 1,5 s; login a registrace závisí na nastavení Firebase | auth_email.py:70-76 |
| 17 | 2FA a znovuověření | 🟡 | Znovuověření jen u smazání účtu, žádné MFA | account.py:44 |
| 18 | Ochrana proti botům | ✅ | Turnstile, ověřený e-mail | auth.py:206-228 |
| 19 | Rate limit | 🟡 | Na straně Portfylu ano; hádání hesla řeší Firebase | rate_limit.py:29-40 |
| 20 | Placená API | 🟡 | AlphaVantage, FMP a OpenFIGI jen s globálním limitem na IP | rate_limit.py |
| 21 | Drahé endpointy | 🟡 | `GET /transactions` a `/account/export` bez stránkování | portfolio.py:774, account.py:73 |
| 22 | SSRF | ✅ | Allowlist Discord webhooků | discord_webhooks.py:15-75 |
| 23 | SQLi a XSS | ✅ | Parametrizované dotazy, React; v CI chybí SAST | — |
| 24 | Validace na serveru | ✅ | Pydantic + 422 | main.py:102-119 |
| 25 | Prompt injection | ➖ | AI byla odstraněna | — |
| 26 | Bezpečnostní hlavičky | 🟡 | Silná CSP; HSTS, XFO a Permissions-Policy chybí (ověřit Cloudflare) | security_headers.py:52-110 |
| 27 | CORS | ✅ | Explicitní seznam; v produkci zbytečně i `localhost` | main.py:128-152 |
| 28 | Buckety | ➖ | Soubory se neukládají | — |
| 29 | Nahrané soubory | 🟡 | Limit 5 MiB, ale bez ochrany proti zip-bombě a bez `defusedxml` | importers/formats/xtb.py, ibkr_flex.py |
| 30 | Slopsquatting | 🟡 | Hashovaný lock, ale chybí postup pro schválení nové závislosti | requirements.lock |
| 31 | Audit závislostí | 🟡 | V CI chybí audit i Dependabot | .github/workflows/ci.yml |
| 32 | Webhook | ✅ | Podpis, deduplikace, re-fetch | billing.py:386-467 |
| 33 | Nároky jen v UI | ✅ | `require_capability` na serveru (pozor na `/api/test-plans`, A4) | entitlements.py:322-344 |
| 34 | Cron endpointy | ✅ | OIDC + service account + advisory lock | internal_jobs.py:118-138 |
| 35 | Citlivá data v lozích | ✅ | Redakce v logu, Sentry i auditu | logging_setup.py:29-55 |
| 36 | Audit trail | 🟡 | Chybí export dat a vytvoření broker připojení | audit.py, account.py:73 |

## 2. Data a provoz (37–86)

| # | Bod | Stav | Poznámka | Důkaz |
|---|---|---|---|---|
| 37 | Oddělená DB dev/prod | ✅ | Lokální Postgres a samostatný GCP projekt | deploy/cloudrun.md §3 |
| 38 | Práva agenta | 🟡 | Produkční Neon URL je zakomentovaná v lokálním `.env`; deletion protection ❓ | .env |
| 39 | Zálohy mimo dosah | ❌ | Jen PITR ve stejném účtu | docs/operations/neon-backup-restore.md |
| 40 | Okno PITR | 🟡 | 6 h; pravidla pro betu chtějí ≥ 7 dní | private-test-retention-policy.md:23 |
| 41 | Obnova vyzkoušená | ✅ | Dvakrát (9/2025), chybí opakování | neon-backup-restore.md |
| 42 | Migrace | ✅ | Alembic, kontrola head při startu, migrační Job | database.py:82 |
| 43 | Tvrdé mazání | 🟡 | Audit log a undo importu ano; transakce se mažou natvrdo | models.py:260, import_undo.py |
| 44 | Test izolace | ✅ | Matice Alice/Bob v CI | ci.yml backend-postgres |
| 45 | Staging | ❌ | Ruční deploy rovnou do produkce | cloudrun.md |
| 46 | CI brána | 🟡 | Testy a locky ano; lint, typy a audit ne; branch protection ❓ | ci.yml |
| 47 | Testy mimo šťastnou cestu | ✅ | Peníze, webhooky, oprávnění, izolace | tests/postgres/ |
| 48 | Rollback | 🟡 | Popsán, ale nevyzkoušen na čas | cloudrun.md ~388 |
| 49 | Vypínače | 🟡 | Env proměnné, každá změna = nová revize | billing_config.py:60 |
| 50 | Správa klíčů | ✅ | Secret Manager + KMS; chybí pravidelná rotace | secrets_crypto.py |
| 51 | Hlášení chyb | 🟡 | Kód hotový, v 11/2026 chybělo DSN v produkci | error_monitoring.py |
| 52 | Logy | ✅ | Correlation id + redakce | logging_setup.py |
| 53 | Health a heartbeat | ✅ | `/livez`, `/health`, monitoring policies | main.py:287-296 |
| 54 | Alerty | 🟡 | Jen jeden e-mail, žádná eskalace | operational-remediation-2026-09-09.md |
| 55 | Stav externích služeb | 🟡 | Stripe, Yahoo, Brevo a Firebase chybí v `/health` | main.py:296-340 |
| 56 | N+1 dotazy | ❌ | Neměří se | — |
| 57 | Indexy | 🟡 | Jen jednosloupcové, složené chybí | models.py:728-731 |
| 58 | Stránkování | 🟡 | U transakcí ano, ostatní neprověřeno | portfolio.py:795-809 |
| 59 | Cache třetích stran | ✅ | TTL + záloha ze starých dat (jen v paměti) | cache.py, market_data.py |
| 60 | Práce mimo request | 🟡 | Backfill běží ve frontě; import a Yahoo v requestu | jobs.py |
| 61 | Timeouty a pool | ✅ | Pool 10+5, timeouty všude | database.py:15-27 |
| 62 | Blokující async | ✅ | Hlídací test | test_event_loop_not_blocked.py |
| 63 | Strop nákladů | 🟡 | Jen budget + `max-instances=5` (budget ❓) | cloudrun.md:257 |
| 64 | Drahá API | 🟡 | Externí placená API nemají strop | rate_limit.py, plans.py |
| 65 | Cron joby | ✅ | Opraveno po incidentu s Neonem | scheduler-monitoring.md |
| 66 | Free tarify | 🟡 | Chybí přehled limitů a spotřeby | — |
| 67 | SPF/DKIM/DMARC | ✅ | 3× PASS (17. 11.) | cloudrun.md:860 |
| 68 | Postmaster a subdoména | 🟡 | Subdoména ano, Postmaster Tools ne | — |
| 69 | Nedoručitelné adresy | 🟡 | Jen blocklist v Brevo | cloudrun.md:821 |
| 70 | Odhlášení marketingu | ➖ | Marketingové e-maily neposíláme | — |
| 71 | Výpadek poskytovatele | 🟡 | Záložní cache a fallback e-mailu; chybí systematický test | market_data.py:49-53 |
| 72 | Dvojitý webhook | ✅ | Deduplikace + test | billing.py:418-428 |
| 73 | Scrapovaný zdroj | 🟡 | yfinance; AlphaVantage a EDGAR jen částečně | market_data.py |
| 74 | Status page | ❌ | — | — |
| 75 | Runbooky | 🟡 | Existují, ale nikdo jiný je nezkoušel | docs/operations/ |
| 76 | Pohotovost a rozbory | ❌ | Jeden člověk, žádná šablona rozboru | incident-tabletop-2026-09-09.md |
| 77 | Duplicitní kód | ❌ | Neměří se | — |
| 78 | Porozumění kódu | 🟡 | Pomáhá mapa architektury | docs/architecture/ |
| 79 | Dokumentace s kódem | 🟡 | Stop hook ano, `--verify` v CI ne; ruční dokumenty se rozcházejí | scheduler-monitoring.md |
| 80 | Lock a audit | 🟡 | Hashované locky, ale bez Dependabotu a auditu | ci.yml |
| 81 | Mrtvý kód | 🟡 | Backend Screeneru a `options` | CLAUDE.md |
| 82 | Peníze jako float | ❌ | `Float` u transakcí a snapshotů | models.py:734-743 |
| 83 | Zaokrouhlení a FX | 🟡 | Chybějící kurz = dnešní; chybí jednotná pravidla zaokrouhlení | fx.py |
| 84 | Časová pásma | 🟡 | `timestamptz` ano; chybí testy na přechod na letní čas | models.py |
| 85 | Duplicitní import | ✅ | Unique `(source, stream, event_id)` | ledger_import.py:68 |
| 86 | Porovnání dat | 🟡 | Stripe a broker ano, součty mezi tabulkami ne | billing_sync.py:256 |

## 3+4. Právo a platby (87–136)

| # | Bod | Stav | Poznámka | Důkaz |
|---|---|---|---|---|
| 87 | Zásady soukromí | 🟡 | Kompletní, ale koncept s `[[DOPLNIT]]` a bez právníka | docs/legal/zasady-ochrany-osobnich-udaju-cs.md |
| 88 | Obchodní podmínky | 🟡 | v0.2 „NEZVEŘEJŇOVAT“, otevřený strop odpovědnosti | docs/legal/podminky-uzivani-cs.md |
| 89 | Identifikace | 🟡 | Chybí DIČ a plátcovství; patička ukazuje jen e-mail | podminky:16-21, LandingFooter.jsx |
| 90 | ODR/ČOI | ✅ | ČOI uvedeno, ODR nezmíněno | podminky:309-313 |
| 91 | Seznam zpracovatelů | ✅ | Ještě chybí region a smluvní strana Brevo/Neon | zasady:97-140 |
| 92 | DPA | ❓ | Brevo DPA označeno „BLOKUJE“ | poznamky-pro-pravnika.md:524 |
| 93 | Cookies a localStorage | ✅ | Tabulka skutečných klíčů | zasady:255-301 |
| 94 | Verze podmínek | 🟡 | Ukládá se; chybí mechanismus pro opětovné odsouhlasení | legal_acceptance.py |
| 95 | Účel–základ–uchování | 🟡 | Ve dvou oddělených tabulkách | zasady:67-83, 158-184 |
| 96 | Export dat | 🟡 | JSON bez billingu, sessions a e-mailu | workspace_export.py |
| 97 | Smazání všude | 🟡 | Data zůstávají ve Stripe, Brevo, PostHogu a `stripe_events` | account_deletion.py:497-535 |
| 98 | Retence | 🟡 | `stripe_events` bez retence | data_retention.py |
| 99 | Únik dat | ✅ | Playbook s lhůtou 72 h | security-incident-response.md |
| 100 | Záznamy čl. 30 | ✅ | Inventář | data-processing-inventory.md |
| 101 | DPIA | ❌ | Chybí zdokumentované posouzení | — |
| 102 | Přenosy mimo EU | 🟡 | DPF a DPA dodavatelů ve stavu „ověřujeme“ | zasady:142-156 |
| 103 | Žádosti subjektů | 🟡 | Chybí evidence a hlídání lhůt | zasady:249-253 |
| 104 | Věk 18+ | ✅ | Checkbox + `age_confirmed` | Register.jsx:229-251 |
| 105 | Bezpečnost čl. 32 | ✅ | — | security-cs.md |
| 106 | DPO | 🟡 | Zdůvodnění je, revize právníka ne | zasady:24-25 |
| 107 | Cookie lišta | ✅ | Odmítnutí rovnocenné; Google a Turnstile se načítají před souhlasem ❓ | ConsentBanner.jsx |
| 108 | Analytika | ✅ | Jen se souhlasem, zatím vypnutá | eventContract.js |
| 109 | Sledování reforem | ❌ | — | — |
| 110 | Odstoupení 14 dní | 🟡 | Chybí potvrzovací e-mail; starý komentář mluví o „ztrátě práva“ | billing.py:66-72, cloudrun.md:1144 |
| 111 | Tlačítko pro odstoupení | ❌ | „Zatím nepostaveno“ | poznamky-pro-pravnika.md:538 |
| 112 | Tlačítko objednávky | 🟡 | „Upgrade to…“ místo „zavazující k platbě“ | Pricing.jsx:404 |
| 113 | Cena s DPH | ✅ | EUR včetně DPH | billing_config.py:21-27 |
| 114 | Obnova a rušení | ✅ | — | Pricing.jsx, billing.py:365 |
| 115 | Referral a promo | 🟡 | „10 dní zdarma pro každý účet“ koliduje s odepřením triálu | welcomeCopy.js:127 |
| 116 | Data Act | 🟡 | Neposouzeno | — |
| 117 | EAA | 🟡 | Chybí audit i prohlášení | — |
| 118 | DPH/OSS | 🟡 | Řeší MoR; stav plátce nevyplněný | poznamky-pro-pravnika.md:198 |
| 119 | Faktury | ❓ | Vystavuje Stripe/Link | — |
| 120 | Volba MoR | ✅ | Zdokumentováno | docs/research/mor-platforms-eu-2026-09-05 |
| 121 | Není investiční rada | 🟡 | V podmínkách a FAQ ano; v aplikaci chybí trvalý disclaimer | podminky:41-54 |
| 122 | Licence tržních dat | ❌ | Bez komerční licence | saas-monetization plán:850-882 |
| 123 | Loga brokerů | ❌ | Chybí „není spojeno s…“ | BrokerIcon.jsx |
| 124 | OSS licence | ❌ | — | — |
| 125 | Uživatelé z USA | ❌ | Chybí rozhodnutí „jen EU“ | — |
| 126 | Webhook | ✅ | Chybí jen alert na padající endpoint | billing.py:385-471 |
| 127 | Dunning | 🟡 | Banner jen na ceníku, žádný e-mail | billing_sync.py:304-308 |
| 128 | SCA u obnovy | ❓ | Záleží na konfiguraci Stripe | billing.py:110-120 |
| 129 | Up/downgrade | 🟡 | UI předem neukáže, co přejde do read-only | entitlements.py:425-490 |
| 130 | Refund při odstoupení | 🟡 | Proti Stripe nikdy neběžel; refund po odstoupení e-mailem chybí | withdrawal-refund.md |
| 131 | Chargeback důkazy | 🟡 | Audit se maže spolu s workspace | billing.py:217-229 |
| 132 | Krytí triálu | ✅ | Balanční test, HMAC | trial-fingerprint-balancing-test.md |
| 133 | Nároky vs. Stripe | 🟡 | Rozdíly se jen logují; stavy paused a refunded nejsou otestované | billing_sync.py:236-285 |
| 134 | Ceník | 🟡 | Chybí doporučený plán, limity a odkaz na podmínky | Pricing.jsx |
| 135 | Chování na limitu | ✅ | Read-only + nabídka upgradu | entitlements.py |
| 136 | Samoobsluha | ✅ | Stripe Portal | billing.py:275-382 |

## 5. UX a přístupnost (137–170)

| # | Bod | Stav | Poznámka | Důkaz |
|---|---|---|---|---|
| 137 | AI vzhled | ✅ | Vlastní teplá paleta | DESIGN.md |
| 138 | Screenshoty | ✅ | Živé snímky ze září, jen anglicky | public/landing/*.png |
| 139 | O nás | 🟡 | Firma uvedena jen v právních textech | — |
| 140 | Reference | ✅ | Poctivé „uzavřená beta“ | welcomeCopy.js:31 |
| 141 | Stránka o bezpečnosti | ✅ | `/security` | docs/legal/security-en.md |
| 142 | Ikony a manifest | 🟡 | Chybí apple-touch-icon, manifest a theme-color | index.html:6-7 |
| 143 | OG tagy | 🟡 | Na veřejných stránkách ano; chybí `twitter:image` | publicPages.js:132-160 |
| 144 | Patička | ✅ | Chybí odkaz na status | LandingFooter.jsx |
| 145 | Hlavní text | ✅ | — | welcomeCopy.js:31-32 |
| 146 | 404, 500, offline | 🟡 | RouteBoundary ano; 404 a offline stránka chybí | RouteBoundary.jsx |
| 147 | Prázdné stavy | ✅ | `EmptyState` + demo | ui/EmptyState.jsx |
| 148 | Načítání | ✅ | Skeletony | ui/Skeleton.jsx |
| 149 | Formuláře | 🟡 | Chyby se neukazují u pole, chybí `aria-invalid` | Login.jsx |
| 150 | Potvrzení mazání | 🟡 | `ConfirmDialog` ano; undo u transakcí chybí | ui/ConfirmDialog.jsx |
| 151 | Zpětná vazba | ✅ | Toast s `aria-live` | ui/Toast.jsx |
| 152 | Souběh | 🟡 | Refetch on focus ano; ochrana proti souběžné úpravě ne | App.jsx |
| 153 | Okrajové případy přihlášení | 🟡 | Chybí změna hesla a e-mailu v nastavení | — |
| 154 | Vypršení session | 🟡 | Tvrdý redirect bez návratu na původní stránku | api.js:114-160 |
| 155 | Tření při přihlášení | 🟡 | Chybí „zobrazit heslo“ a passkeys | Register.jsx |
| 156 | Bezpečnost účtu v UI | 🟡 | Seznam sessions ano, 2FA ne | SessionsCard.jsx |
| 157 | Aktivační moment | ✅ | `user_activation_reached` | eventContract.js |
| 158 | První spuštění | ✅ | Demo, import, broker | Onboarding.jsx |
| 159 | Import | ✅ | Návody, náhled, undo | Import.jsx |
| 160 | Čas do hodnoty | 🟡 | Neměří se | — |
| 161 | Mobil | 🟡 | Spodní lišta a 44px cíle ano; šířka 375 px netestována | MobileBottomNav.jsx |
| 162 | Mobilní formuláře | 🟡 | `inputMode` jen na 2 místech | — |
| 163 | Šest chyb a11y | ❓ | Neprošlo axe ani Lighthouse; `lang="en"` | index.html:2 |
| 164 | Klávesnice a fokus | ✅ | Focus trap, skip link | Modal.jsx, AppShell.jsx |
| 165 | ARIA | ❓ | Používá se střídmě, neověřeno | — |
| 166 | Grafy a barva | 🟡 | DeltaPill ano; grafy bez textové alternativy | DeltaPill.jsx |
| 167 | Bundle | ✅ | Lazy routy, ~84 KB gzip, guard (v CI ❓) | landing-bundle-baseline.json |
| 168 | Core Web Vitals | ❌ | Chybí `web-vitals` | package.json |
| 169 | Obrázky a fonty | 🟡 | PNG místo WebP | public/landing |
| 170 | Cache a CDN | ❓ | Pro `/assets` chybí v kódu `immutable` | spa_serving.py:96-124 |

## 6+7. SEO, komunikace, admin (171–195)

| # | Bod | Stav | Poznámka | Důkaz |
|---|---|---|---|---|
| 171 | SPA skořápka | ✅ | Prerender s kontrolou | scripts/prerender.mjs |
| 172 | Title a description | ✅ | — | publicPages.js:140 |
| 173 | Canonical, HTTPS, 404 | 🟡 | Měkká 404; HTTP→HTTPS a `www` chyběly (22. 11.) | spa_serving.py:111-124 |
| 174 | robots a sitemap | ✅ | — | publicPages.js:166-204 |
| 175 | JSON-LD | 🟡 | FAQPage a Offer záměrně chybí | publicPages.js:77-121 |
| 176 | hreflang | ✅ | cs, en, de + x-default | publicPages.js:62-72 |
| 177 | Obsah pro roboty | 🟡 | `/pricing` byl za Cloudflare Access | seo-baseline.md |
| 178 | Funnely | 🟡 | Kontrakt ano, v produkci vypnuto; chybí monetizační události | eventContract.js |
| 179 | Analytika a soukromí | 🟡 | Čeká na právní revizi | analyticsClient.js |
| 180 | Chyby a alerty | ➖ | Viz bod 51 | — |
| 181 | Transakční e-maily | 🟡 | DMARC `p=none`, Brevo přepisuje odkazy | cloudrun.md:858 |
| 182 | Nastavení upozornění | 🟡 | Jen Discord webhook | Settings.jsx:323 |
| 183 | Changelog | ❌ | — | — |
| 184 | Nápověda a kontakt | 🟡 | Nápověda ano; v aplikaci chybí kontakt a doba odpovědi | HelpLink.jsx |
| 185 | Feedback a roadmapa | ❌ | — | — |
| 186 | Export | 🟡 | JSON nejde znovu naimportovat | workspace_export.py |
| 187 | Smazání: vysvětlení | 🟡 | Dialog nezmiňuje zálohy a zpracovatele | DataPrivacySettings.jsx |
| 188 | Nastavení na účtu | 🟡 | Jen v localStorage | languages.js |
| 189 | Týmy | ➖ | Jen jeden uživatel | — |
| 190 | Rušení předplatného | 🟡 | Přes Stripe Portal; chybí dotaz na důvod a nabídka pauzy | billing.py:365-379 |
| 191 | Dunning | 🟡 | Grace period ano; e-mail ani banner ne | billing_sync.py:240-245 |
| 192 | Lifecycle e-maily | ❌ | Jen 6 transakčních typů | emails/catalog.py:29-34 |
| 193 | Formáty | 🟡 | Locale podle měny, datum `en-US` | lib/format.js |
| 194 | Překlady | 🟡 | Právní texty jen cs/en; chybí kontrola rodilým mluvčím | — |
| 195 | Admin panel | ❌ | Jen `manage_beta.py` | — |

---

## Co ověřit mimo kód (❓ a nastavení v cloudu)

- **GCP:** budget alerty, deletion protection, `SENTRY_DSN` v produkci, branch protection na GitHubu.
- **Neon:** okno PITR (je to 7 dní?), tarif, záloha mimo účet.
- **Cloudflare:** HSTS, Always Use HTTPS, redirect `www`, `Cache-Control` pro `/assets`, blokace `/docs`.
- **Firebase:** email enumeration protection, omezení API klíče.
- **Stripe:** SCA při obnově předplatného, stavy paused a refunded, potvrzovací e-maily o zrušení.
- **Smlouvy:** DPA s Brevo, Neonem a Cloudflare; DPF certifikace US dodavatelů.

## Opraveno ve vlně 1 (2026-12-04, v kódu, zatím nenasazeno)

- **12 Interní nástroje:** cloud už nemá `/docs`, `/redoc` ani `/openapi.json` a CORS nepovoluje vývojové adresy. `/health` zůstává veřejný.
- **26 Bezpečnostní hlavičky:** HTML dostává `Permissions-Policy`, `X-Frame-Options` a mimo lokální edici HSTS. Po nasazení musí `curl -sI https://portfyl.com/` ukázat právě jednu hlavičku `strict-transport-security` (Cloudflare může přidat vlastní).
- **29 Nahrané soubory:** sdílený parser odmítá `DOCTYPE`/`ENTITY` a XLSX se před otevřením kontroluje na zip-bombu.
- **3 / 31 / 80 Klíče v gitu a audit závislostí:** workflow `security.yml` (pip-audit, npm audit, gitleaks) a Dependabot jsou přidané. První běh bude červený: pip-audit hlásí 8 nálezů ve 4 balíčcích (certifi, opentelemetry-api, pyasn1, soupsieve), npm audit 10 nálezů v dodávaných závislostech (firebase, dompurify, follow-redirects, re2js, react-router, websocket-driver). Oprava změní lockfiles a `package.json`, takže je to samostatný úkol. Gitleaks může označit jednorázový `oobCode` v `.playwright-mcp`.
- **36 Audit trail:** export dat zapisuje událost `account.data.exported`. Vytvoření broker připojení je podle plánu už auditované, původní poznámka byla chybná.
- **Tři opravy plánování z roadmapy:** broker připojení už byla auditovaná, Flex importér už měl ochranu proti DOCTYPE (nově jen sdílená), a Capacitor origins (`https://localhost`, `capacitor://localhost`) musí zůstat povolené.
- **Mezera:** test `test_auth_coverage.py` kontroluje jen `/api`; interní cesty `/internal/jobs/*` chrání bearer token a test je nehlídá.
- **Zbývá z vlny 1:** nasadit a ověřit hlavičky a `/docs`, aplikovat dvě alertovací politiky v GCP, rozhodnout o povinných kontrolách v branch protection (až po opravě nálezů).

## Related

- [[Portfyl]]
- [[2026-12-03-vibe-coded-saas-gaps]]
