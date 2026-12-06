---
plan_format: 1
title: "W3 Provoz a odolnost: kódové a dokumentační části"
project: portfyl
status: in-progress
created: 2026-12-06
approved: 2026-12-06
updated: 2026-12-06
branch: wave/w3-ops-code
spec: 2026-12-03-portfyl-vibe-gaps-roadmap.md
phases:
  - name: "F1 Stav poskytovatelů v /health (55)"
    status: todo
  - name: "F2 Denní stropy placených API (63, 64 jen kódová část)"
    status: todo
  - name: "F3 Testy výpadku Yahoo a Brevo (71)"
    status: todo
  - name: "F4 Dokumenty: free tarify (66), šablona rozboru a revize runbooků (75, 76)"
    status: todo
  - name: "F5 Integrace: celá sada testů, architektonická mapa, hub"
    status: todo
needs_user:
  - "Integrátor doplní do deploy/cloudrun.md poznámky z docs/operations/provider-daily-caps.md (volitelné env PORTFYL_DAILY_CAP_*), tento plán na deploy/cloudrun.md nesahá"
  - "Zakladatel ověří v konzolách čísla ve free tarifech (docs/operations/free-tier-limits.md má sloupec Ověřeno)"
  - "Pohotovost (zakladatel + zástup) a skutečné cvičení runbooků vyžadují rozhodnutí člověka (75, 76)"
---

# W3 kódové a dokumentační části

Rozsah: jen body z roadmapy W3, které nepotřebují konzoli ani deploy konfiguraci.
Vynechané body (konzole, deploy, jiný vlastník) jsou vypsané na konci.

Pravidla: žádná migrace, žádný zásah do hotspotů (`alembic/versions`,
`EXPECTED_ALEMBIC_HEAD`, lockfily, `package.json`, `ci.yml`, `deploy/cloudrun.md`),
synchronní `def` pro práci s DB, redigované logy, fail-closed.

## F1 Stav poskytovatelů v `/health` (55)

Nový modul `backend/provider_health.py`: paměť procesu (per instance), zámek,
`record_success(name)` / `record_failure(name)` a `snapshot(name)`.
Stav: `ok` (poslední výsledek úspěch), `degraded` (poslední výsledek selhání),
`unknown` (žádný výsledek v posledních 15 minutách, tedy bez provozu).
Výstup nese jen stav a časy, žádné texty chyb, klíče ani e-maily.

Měřicí body (jen zaznamenání výsledku, žádné nové volání ven):

- Yahoo: `market_data._raw_info`, `_fetch_attr`, `download`.
- Brevo: `BrevoTransport._record_success/_record_failure` (včetně probe).
- Stripe: `StripeClient._request` (síťová chyba, 5xx a 429 je selhání, 4xx je úspěch spojení).
- Firebase: `FirebaseIdentityVerifier` (selhání jen při chybě infrastruktury,
  ne při odmítnutém tokenu).

`/health` dostane `checks.providers` s klíči `yahoo`, `brevo`, `stripe`, `firebase`.
Brevo: `disabled`, když mailer není nastaven, `degraded`, když health flag
vypnul odesílání. Stripe: `disabled`, když billing není zapnutý. Celkový
`status` zůstává dán jen databází a scheduler jobs, protože alert
"Dependency health fails" by jinak budil kvůli výpadku cizí služby.

Testy (TDD): `backend/tests/test_provider_health.py`, rozšíření `test_health.py`.

## F2 Denní stropy placených API (63, 64)

Nový modul `backend/provider_budget.py`: `consume(provider)` před každým
odchozím voláním; po vyčerpání `ProviderBudgetExceeded`.
Strop z env `PORTFYL_DAILY_CAP_<PROVIDER>` (nepovinné, bezpečný výchozí).
Výchozí: AlphaVantage 25 (free tarif), OpenFIGI 2000 požadavků, FMP 250
(klient FMP v kódu není, strop je připraven pro budoucí klient).
Neplatná hodnota = výchozí strop s varováním, `0` = poskytovatel zablokován.
Cloud: sdílený počítadlo přes existující `rate_limit.consume_rate_limit`
(tabulka `rate_limit_buckets`, okno 86400 s, UTC) bez migrace; lokálně a v
testech počítadlo v procesu. Chyba DB při počítání = fail-closed.
Napojení: `alphavantage_client._get` (přes `asyncio.to_thread`, DB práce
nesmí na event loop), `OpenFigiClient.map_isins` (sync).
Testy: `backend/tests/test_provider_budget.py`.

## F3 Odolnost vůči výpadku (71)

`backend/tests/test_provider_outage.py`: Yahoo dole (yfinance vyhazuje
výjimky, vrací prázdno, timeout): `get_info`, `download`, `ticker_attrs`
vrací prázdné hodnoty a nepadají, zaznamenají `degraded`. Brevo dole
(timeout, 5xx, síť): `send_account_notice` vrací `False` a nevyhazuje, po
třech selháních transport přestane volat ven, `/health` ukáže `brevo: degraded`,
a zaregistrovaná cesta (HTTP) vrací kontrolovanou odpověď místo 500.

## F4 Dokumenty (66, 75, 76)

Dvě nezávislé části pro paralelní subagenty (disjunktní soubory):

- `docs/operations/free-tier-limits.md` (66): tabulka Neon CU-h, Brevo, Sentry,
  PostHog, Firebase: limit, jak se spotřeba měří v kódu a kde ji vidět, co se
  stane po vyčerpání, sloupec Ověřeno. Čísla, která nejdou ověřit z kódu,
  se označí jako neověřená.
- `docs/operations/incident-postmortem-template.md` (76) a revize existujících
  runbooků očima nového čtenáře (75): opravit ověřitelné chyby proti kódu,
  vypsat neověřené.

## F5 Integrace

`python -m pytest tests/ --ignore=tests/postgres`, `plans check`,
`python scripts/build_obsidian_architecture.py`, aktualizace hubu
`Deploy and operations` (a `Jobs and Cloud Scheduler`, pokud se změní tok).
Neběží: `tests/postgres` (integrátor).

## Vynecháno

38, 39, 40, 45, 48, 49, 51, 54, 68, 69, 73, 74 (konzole, deploy nebo licence)
a rate limit na `/account/export` (potřebuje nové env v deploy konfiguraci,
kód exportu vlastní agent W7).
