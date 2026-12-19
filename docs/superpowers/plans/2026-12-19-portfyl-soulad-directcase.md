---
plan_format: 1
title: "Portfyl: úpravy podle právních odpovědí DirectCase (10 dotazů)"
project: portfyl
status: in-progress
created: 2026-12-19
approved: 2026-12-19
updated: 2026-12-19
branch: docs/directcase-compliance-plan
phases:
  - name: "V0 Zápis výsledků (poznámky pro právníka, CHECK.md)"
    status: done
  - name: "V1 Texty: podmínky, zásady, testy vyváženosti"
    status: in-progress
  - name: "V2 Platby I: důkazní tabulka, ceník, potvrzovací e-mail"
    status: in-progress
  - name: "V3 Platby II, zkušební období, cookies, Sentry"
    status: in-progress
  - name: "V4 Upgrade, hodnocení analytiků, doporučovací program"
    status: todo
  - name: "V5 Úklid sloupce, logy v EU, zveřejnění textů"
    status: todo
needs_user:
  - "Telefonní číslo provozovatele (stačí hlasová schránka); bez něj nejde ceník, e-mail ani podmínky (CHECK 5.1)."
  - "Rozhodnutí o jazycích: (a) placení a registrace jen česky a anglicky (doporučeno), nebo (b) překlad podmínek, zásad a souhrnu před objednávkou do 9 jazyků. Úloha T2.2 je napsaná pro (a)."
  - "Rozhodnutí o zemích: placené tarify jen EU/EHP (doporučeno), nebo i Spojené království a USA (pak britský zástupce a místní prověrka). Úloha T2.2 je napsaná pro EU/EHP s možností země později přidat."
  - "Znovu rozhodnout hodnocení analytiků: 2026-12-19 jsi rozhodl je ponechat s větou „nejde o doporučení“; DirectCase říká, že to nestačí (MAR). Doporučuji skrýt v cloudu (T4.2)."
  - "Potvrdit strop odpovědnosti vůči firmám: 250 EUR (doporučeno, pod 100 EUR hrozí neplatnost)."
  - "Doplnit náklad jednoho zkušebního období v EUR (data, servery) do testu vyváženosti (T1.3)."
  - "Dotazy na podporu Stripe (CHECK 5.8) a uložení smluv o zpracování a výpisů z DPF (CHECK 5.9)."
  - "Souhlas se změnami v produkci: zapnutí úklidu Firebase (T3.4), přesun logů do EU (T5.2), nasazení."
  - "Podpis advokáta pod texty (CHECK 5.3); platby zapnout až po 1. 1. 2027."
---
# Portfyl: úpravy podle právních odpovědí DirectCase

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Cíl:** uvést texty a aplikaci do souladu s 38 závěry z odpovědí DirectCase.ai (dotazy 1–10), aby šlo před veřejným spuštěním zapnout registraci a po 1. 1. 2027 platby.

**Architektura:** nejdřív se opraví texty (žádný kód), pak se ve vlnách mění kód. Každá vlna má úlohy s oddělenými soubory. Sdílená místa vlastní v jedné vlně vždy jen jedna úloha: migrace + `backend/database.py`, `backend/routers/billing.py`, překlady `frontend/src/i18n/messages/*.js` a `backend/emails/locales/`. Mazání sloupce (destruktivní) má vlastní poslední vlnu.

**Technologie:** FastAPI + SQLAlchemy + Alembic (PostgreSQL), React + Vite + Vitest, Stripe Managed Payments, Brevo, Firebase Auth.

**Podklady:** odpovědi `C:\Users\tomzo\Documents\Portfyl-DirectCase\odpoved-1.txt` až `odpoved-10.txt`; dotazy `docs/legal/directcase-dotazy.md`; souhrn výsledků `docs/legal/poznamky-pro-pravnika.md`, oddíl „Výsledky DirectCase.ai (2026-12-19)“ (číslování bodů 1–38 níže odkazuje tam); směrnice 2011/83 v `docs/legal/eu-law/`.

## Stav k 2026-12-19 (práce zastavena majitelem)

Na pokyn majitele je větev `docs/directcase-compliance-plan` včetně rozdělaných oprav sloučená do
`main` (2026-12-19). **Nasazeno není nic.** Na sloučeném stavu prošly celé sady backend (SQLite),
PostgreSQL, `npm test`, `npm run test:cloud` a oba buildy; 5 zastaralých testů bylo upraveno a
jejich soubory puštěny znovu. Před nasazením z `main` je potřeba migrace 0039 a podívat se na
nedokončené texty níže.

**Hotovo (commitnuto, prošlo kontrolou):**
- T0.1 Zápis výsledků DirectCase, CHECK.md 5.7–5.9.
- T2.1 Tabulka `legal_evidence` (migrace 0039), včetně opravy po kontrole: důkaz i pro starší účty
  při smazání, cloud s platbami nenastartuje bez `PORTFYL_TRIAL_FINGERPRINT_KEY`. PostgreSQL sada
  prošla až při slučování do `main`.
- T2.4 Tlačítko pro odstoupení svítí 3 dny po konci lhůty, zobrazený konec lhůty beze změny.
- T3.2 Texty zkušebního období „1× na osobu, bez karty“ (9 jazyků), hláška o odmítnutí s
  odkazem na support@, neutrální nápověda PEG. `lastmod` srovnávacích stránek záměrně beze změny.
- T3.3 Limit 5 zkušebních období z jedné sítě za 30 dní, neověřená registrace 14 dní.
- T3.5 Skript Google až po kliknutí (i v dialogu smazání účtu), cookie souhlasu s verzí a časem.
- T3.6 Sentry bez `portfolio_id` (adresy i breadcrumbs), Stripe události 90 dní, beta pozvánky 30 dní.

**Hotovo, ale čeká oprava po kontrole:**
- T1.1, T1.2, T1.3 Texty (podmínky, zásady, testy vyváženosti, záznamy o činnostech, DPIA) jsou
  napsané a commitnuté. Kontrola vlny V1 našla 6 nesrovnalostí mezi dokumenty (DPIA zastaralá;
  různý popis porovnání u doporučení; chybí doba uchování záznamů o doporučení; čl. 4a.6 slibuje
  oznámení u jednotlivého doporučení; evidence žádostí o výmaz; výmaz otisku podmíněný vs.
  nepodmíněný). Oprava zastavena v půlce: 4 dokumenty (`docs/compliance/dpia-screening.md`,
  `referral-balancing-test.md`, `trial-fingerprint-balancing-test.md`,
  `zaznamy-o-cinnostech-zpracovani.md`) jsou upravené a commitnuté bez druhé kontroly; **podmínky a
  zásady ještě opravené nejsou**.
- T2.3 Potvrzovací e-mail s PDF podmínek, telefonem a větou o online odstoupení; e-mail při
  přechodu na Free (commitnuto). Kontrola našla 2 důležité nedostatky (předplatné bez záznamu z
  checkoutu nedostane potvrzení ani stopu; chybějící PDF se nikde nehlásí). Opravy jsou commitnuté
  (`backend/billing_notices.py`, e-mailové texty v 7 jazycích, testy), testy zelené, druhá kontrola
  neproběhla. Přiložená PDF jsou z návrhu podmínek, při zveřejnění se musí vygenerovat znovu.

**Nehotovo:**
- T2.2 Ceník, souhlas s cenou, jen EU/EHP, jazyky: nezačato, čeká na rozhodnutí majitele
  (jazyky, země). `backend/operator_identity.py` už existuje (z T2.3).
- T3.1 Odstoupení přes podporu Link (`charge.refunded`) a zápis důkazu u odstoupení tlačítkem:
  zastaveno, bez změn v kódu.
- T3.4 Zapnutí úklidu neověřených účtů v produkci: čeká na souhlas majitele.
- T4.1 Nová lhůta při upgradu: nezačato (zadání připraveno).
- T4.2 Hodnocení analytiků a férová cena v cloudu: nezačato, čeká na rozhodnutí majitele.
- T4.3 Doporučovací program: zastaveno, bez změn v kódu (zadání a rozhodnutí připravena).
- T5.1–T5.4 Smazání sloupce, logy v EU, zveřejnění textů, závěrečné ověření: nezačato.
- Body do `CHECK.md`, které agenti připravili jen v reportech a nejsou zapsané: 3.9 (důkaz po
  smazání účtu), 2.3 a 8.8 (PDF v potvrzení, e-mail o přechodu na Free), ruční kontrola
  přihlášení přes Google v prohlížeči (včetně Safari), neúspěšná platba a konec odkladu ve Stripe
  test režimu, nastavení uchování v Sentry, smazání přijatých beta pozvánek při spuštění.

Podrobný záznam (zadání, reporty, kontroly, rozhodnutí) je v
`.superpowers/sdd/2026-12-19-portfyl-soulad-directcase/` (mimo git).

## Globální omezení

- Pracuje se na větvích z `docs/owner-decisions-2026-12-19` (je o 7 commitů před `main`), každá úloha ve vlastní pracovní kopii.
- Texty podmínek a zásad: každá změna v CS i EN současně (`podminky-uzivani-cs.md` + `terms-of-service-en.md`, `zasady-ochrany-osobnich-udaju-cs.md` + `privacy-policy-en.md`). Co je nejisté, dostane značku `[[PRÁVNÍK]]`, nic se netvrdí bez podkladu.
- Lhůta pro odstoupení zůstává `WITHDRAWAL_DAYS = 14`; nic nesmí okno zkrátit.
- Nová lhůta uchování důkazů: **3 roky** u platících, **1 rok** u neplatících (bod 3).
- Limit zkušebního období z jedné IP: **5 za 30 dní** (bod 17). Neověřená registrace: **14 dní** (bod 18).
- Text zkušebního období ve všech jazycích odpovídá „10 dní Pro zdarma na vyzkoušení (1× na osobu, bez karty)“.
- Každá nová ruční kontrola jde do `CHECK.md` ve stejné změně (Proč / Postup / Má vyjít / Stav).
- Změna mechaniky se kontroluje i na portfyl.com (landing, srovnávací a obsahové stránky), viz `CLAUDE.md`.
- Frontend: před změnou číst `DESIGN.md`. Po změně kódu `python scripts/build_obsidian_architecture.py`.
- Migrace: jedna hlava, `EXPECTED_ALEMBIC_HEAD` ve stejné změně; `alembic upgrade head` jen na vlastní testovací DB.

## Na co si dát pozor při kontrole

- Smazání účtu uprostřed odstoupení: důkaz o odstoupení se musí zapsat **před** výmazem a výmaz ho nesmí smazat (cizí klíče nesmí mít CASCADE na uživatele ani workspace).
- Odstoupení přes podporu Link přijde jako `charge.refunded` u účtu, který mezitím zmizel: webhook nesmí spadnout a nesmí poslat e-mail na smazanou adresu.
- Upgrade a pak smazání účtu ve lhůtě upgradu: vrátí se jen platba za upgrade, ne původní měsíc, jehož lhůta už uplynula.
- Zákazník v časovém pásmu UTC−4 objedná 31. 12. ve 23:00: tlačítko pro odstoupení musí svítit až do konce jeho 14. dne (+ rezerva 3 dny).
- Uživatel v okně smazání účtu s přihlášením heslem: skript Google se nesmí načíst vůbec, ani po otevření dialogu.

---

## V0 Zápis výsledků (hotovo spolu s tímto plánem)

### Úloha T0.1: Poznámky pro právníka a CHECK.md

**Soubory:** `docs/legal/poznamky-pro-pravnika.md` (nový oddíl „Výsledky DirectCase.ai (2026-12-19)“), `CHECK.md` (nové body 5.7–5.9).

- [x] Zapsat 38 závěrů, zdroje a co zůstává na advokátovi.
- [x] Do `CHECK.md` přidat ruční kroky majitele: 5.7 ověření DirectCase advokátem, 5.8 dotazy na Stripe, 5.9 smlouvy o zpracování a výpisy DPF.
- [x] Commit na `docs/directcase-compliance-plan`.

---

## V1 Texty (bez kódu; tři úlohy paralelně, oddělené soubory)

### Úloha T1.1: Obchodní podmínky CS + EN

**Soubory:** `docs/legal/podminky-uzivani-cs.md`, `docs/legal/terms-of-service-en.md`.

- [ ] Body 7, 15 (čl. 4.3), 21–23, 25–26 (čl. 4a), 8 (čl. 5.5: jak se počítá 14denní odklad), 38 (čl. 5.4, 13.2, licence bez § 46 AZ + ochrana databáze), 5 (čl. 6.6: lhůta upgradu běží od objednání upgradu, vrací se jen platba za vyšší tarif), 36 (čl. 14.3: 250 EUR, se značkou `[[ROZHODNOUT]]`, dokud majitel nepotvrdí), 37 (čl. 17.1: kontaktní místo DSA čl. 11 a 12, jazyky cs/en), 11 (nový článek: placené tarify jen pro spotřebitele s bydlištěm v EU/EHP), 2 (vzorová věta „Můžete rovněž uplatnit své právo odstoupit od smlouvy online na …“ v poučení a ve formuláři).
- [ ] Ověřit: `cd frontend && npm run check:legal` vypíše jen dříve známé značky (`[[DOPLNIT]]` telefon, `[[PRÁVNÍK]]`), žádné rozbité odkazy; `npm test -- Legal` projde.
- [ ] Commit `docs(legal): terms per DirectCase answers 1-10`.

### Úloha T1.2: Zásady CS + EN a záznamy o činnostech

**Soubory:** `docs/legal/zasady-ochrany-osobnich-udaju-cs.md`, `docs/legal/privacy-policy-en.md`, `docs/compliance/zaznamy-o-cinnostech-zpracovani.md`.

- [ ] Body 16 (čl. 3: automatizované rozhodnutí o zkušebním období a doporučení, právo na lidský přezkum přes support@), 19 (čl. 6: lhůty běží od vzniku otisku; čl. 7: u otisku brokera je pro smazání potřeba číslo účtu), 29 (odstranit `portfyl_getting_started`; PostHog: skutečná doba, nebo úklid profilu jako úloha T3.5; Stripe události 180 → 90 dní podle T3.6; skript Google „až po kliknutí“), 30 (Cloudflare jedna role + Turnstile zvlášť), 31 (u každého dodavatele konkrétní titul předání, doplnit Sold through Link, LLC; zmínka o C-703/25 P a SCC jako záloze), 3 (nový řádek: důkazní záznamy 3 roky / 1 rok), 34–35 (beta pozvánky 30 dní, daňové doklady 10 let, podpora 1 rok / reklamace a GDPR 3 roky, logy v EU), 33 (Polymarket jen po výslovném souhlasu, až bude rozhraní).
- [ ] Opravit záznamy o činnostech (skript Google, Cloudflare role).
- [ ] Ověřit: `npm run check:legal` jako v T1.1; `grep -n "portfyl_getting_started" docs/legal` nic nenajde.
- [ ] Commit `docs(legal): privacy policy per DirectCase answers 6-10`.

### Úloha T1.3: Testy vyváženosti, Data Act, podklady

**Soubory:** `docs/compliance/trial-fingerprint-balancing-test.md`, nový `docs/compliance/referral-balancing-test.md`, `docs/compliance/dpia-screening.md`, `docs/legal/directcase-dotazy.md`.

- [ ] Zkušební období: smazat zastaralou větu v oddílu 6, doplnit IP 5/30 a 14 dní, cena jednoho zkušebního období jako `[[DOPLNIT majitel]]` (needs_user), `email_fingerprint` u doporučení = zrušit (T4.3).
- [ ] Nový test vyváženosti pro doporučování (bod 24): účel, nutnost, bez IP otisku, doba uchování 1 rok od posledního doporučení, lidský přezkum (bod 23). Končí oddílem `## Related` s odkazem na hub Billing.
- [ ] Data Act (bod 38): krátký oddíl v `dpia-screening.md`, proč se kapitola II na Portfyl nevztahuje (není propojený výrobek).
- [ ] `directcase-dotazy.md`: opravit tvrzení o „férové ceně“ (frontend ji nezobrazuje).
- [ ] Ověřit: `python scripts/build_obsidian_architecture.py --report` bez nových sirotků.
- [ ] Commit `docs(compliance): balancing tests and Data Act note per DirectCase`.

---

## V2 Platby I (čtyři úlohy paralelně)

Vlastnictví sdílených míst ve V2: migrace + `database.py` + `models.py` = T2.1; `routers/billing.py` + `frontend/src/i18n/messages/*.js` = T2.2; `backend/emails/` = T2.3.

### Úloha T2.1: Důkazní tabulka, která přežije smazání účtu (bod 3)

**Soubory:**
- Vytvořit: `backend/alembic/versions/0039_legal_evidence.py`, `backend/legal_evidence.py`, `backend/tests/test_legal_evidence.py`
- Upravit: `backend/models.py`, `backend/database.py` (`EXPECTED_ALEMBIC_HEAD = "0039_legal_evidence"`), `backend/legal_acceptance.py`, `backend/account_deletion.py` (`_record_withdrawal_completed`, `_erase_workspace`), `backend/retention.py`, `backend/jobs.py`

**Rozhraní:**
- Tabulka `legal_evidence` (globální, bez RLS, bez cizích klíčů na `users`/`workspaces`): `id uuid`, `kind text` (`terms_accepted` | `withdrawal` | `refund`), `subject_ref text` (HMAC uživatele přes `trials.keyed_hash("legal_evidence", str(user_id), env)`), `stripe_ref text null` (subscription nebo charge id), `payload jsonb` (verze podmínek a zásad, potvrzení 18+, částka, měna, čas), `paid boolean`, `created_at timestamptz`, `expires_at timestamptz`.
- Produkuje: `record_evidence(db, *, kind: str, user_id: UUID, paid: bool, payload: dict, stripe_ref: str | None, now: datetime, env: Mapping[str, str]) -> UUID`; `purge_expired_evidence(db, now: datetime) -> int`. `expires_at = now + 3 roky` při `paid`, jinak `now + 1 rok`.

- [ ] **Krok 1: failing testy** v `test_legal_evidence.py`:
  - `test_paid_evidence_expires_after_three_years`: `expires_at - created_at == timedelta(days=3*365)`.
  - `test_free_evidence_expires_after_one_year`: `== timedelta(days=365)`.
  - `test_terms_acceptance_survives_account_deletion`: po `attach_to_new_user` a `delete_workspace_now` zůstane 1 řádek `kind="terms_accepted"` s verzemi z `LEGAL_TERMS_VERSION` / `LEGAL_PRIVACY_VERSION`.
  - `test_withdrawal_evidence_written_before_erasure`: smazání ve 14denní lhůtě zanechá řádky `withdrawal` a `refund` s částkou vrácenou ze Stripe fake klienta.
  - `test_purge_expired_evidence_keeps_live_rows`.
- [ ] **Krok 2:** `cd backend && python -m pytest tests/test_legal_evidence.py -v` → FAIL (modul neexistuje).
- [ ] **Krok 3:** migrace 0039 (jen přidání tabulky, bezpečné při běžících starších instancích), model, modul, volání z `attach_to_new_user` a `_record_withdrawal_completed`, `purge_expired_evidence` v denním úklidu vedle `purge_stripe_events`.
- [ ] **Krok 4:** testy projdou; `python -m pytest tests/ --ignore=tests/postgres -q` zelené; PostgreSQL sada `tests/postgres/` na vlastní testovací DB (kontrola, že tabulka nemá RLS a výmaz workspace ji nemaže).
- [ ] **Krok 5:** do `CHECK.md` bod 3.9 „Po smazání účtu ve lhůtě zůstane důkaz o odstoupení“ (SQL dotaz na `legal_evidence`). Commit `feat(legal): evidence table that outlives account deletion`.

### Úloha T2.2: Ceník a souhlas před objednávkou, jen EU/EHP (body 1, 6, 11)

**Soubory:**
- Vytvořit: `backend/operator_identity.py` (jméno, adresa, IČO, e-mail, telefon z env `PORTFYL_OPERATOR_PHONE`), `backend/tests/test_checkout_precontract.py`
- Upravit: `backend/routers/billing.py` (`create_checkout`), místo, které dnes plní `/api/capabilities` (přidat `operator`), `frontend/src/pages/Pricing.jsx`, `frontend/src/components/billing/CheckoutDisclosure.jsx`, `frontend/src/components/billing/ImmediateStartConsent.jsx` + test, `frontend/src/i18n/messages/*.js`

**Rozhraní:**
- Produkuje: `OPERATOR: Mapping[str, str]` (`name`, `address`, `company_id`, `email`, `phone`); `PAID_COUNTRIES: frozenset[str]` = EU 27 + IS, LI, NO; env `PORTFYL_PAID_COUNTRIES_EXTRA` (čárkami, prázdné) pro pozdější GB/US.
- Audit `billing.checkout.created` nově nese `plan`, `price_amount`, `currency`, `consent_text_version`, `consent_at` (UTC ISO), `country`.

- [ ] **Krok 1: failing testy:**
  - `test_checkout_rejects_country_outside_eea`: země `US` (stejný zdroj jako hlavička země z plánu úklidu 2026-12-19, Cloudflare `CF-IPCountry`) → HTTP 403 s kódem `paid_plans_eea_only`.
  - `test_checkout_audit_records_price_and_consent_time`: audit obsahuje `price_amount == 599` pro Investor a `consent_at` není prázdné.
  - Vitest `CheckoutDisclosure.test.jsx`: zobrazí jméno, adresu, e-mail, telefon, „Cena není přizpůsobena na základě automatizovaného rozhodování“ a požadavky na prohlížeč.
  - Vitest `ImmediateStartConsent.test.jsx`: text obsahuje „ještě před uplynutím lhůty pro odstoupení“; políčko není předem zaškrtnuté.
- [ ] **Krok 2:** testy FAIL.
- [ ] **Krok 3:** implementace; telefon se zobrazí, jen když je vyplněný; při chybějícím `PORTFYL_OPERATOR_PHONE` a `PORTFYL_BILLING_ENABLED=1` cloud start selže (fail closed, test `test_billing_requires_operator_phone`).
- [ ] **Krok 4 (jazyky, varianta a):** na `/pricing` a `/register` v jazycích mimo cs/en ukázat upozornění „Podmínky jsou k dispozici v češtině a angličtině“ s přepnutím do angličtiny; tlačítko objednávky je v jiném jazyce neaktivní. Vitest `Pricing.test.jsx::disables_order_outside_cs_en`. Pokud majitel zvolí (b), tento krok nahradí úloha na překlad.
- [ ] **Krok 5:** `npm test`, `npm run test:cloud`, `npm run build:cloud`, backend testy zelené. Nový bod `CHECK.md` 2.7 „Ceník ukazuje telefon a větu o ceně“. Commit.

### Úloha T2.3: Potvrzovací e-mail s PDF a e-mail při přechodu na Free (body 2, 8)

**Soubory:**
- Vytvořit: `scripts/export_legal_pdf.mjs` (headless Chrome z vykreslené stránky `/terms`), `backend/legal_docs/` (PDF podle verze a jazyka), `backend/tests/test_contract_confirmation_pdf.py`
- Upravit: `backend/emails/transport.py` (přílohy v Brevo API), `backend/emails/catalog.py`, `backend/emails/locales/*.py`, `backend/billing_notices.py` (`contract_confirmation_params`, `send_contract_confirmation`, nové `notify_downgraded_to_free`), místo, kde končí odklad `in_grace` (`backend/billing_sync.py`)

**Rozhraní:**
- `send(..., attachments: Sequence[tuple[str, bytes, str]] = ())` v transportu (název, data, MIME).
- `terms_pdf(version: str, lang: str) -> bytes` v `billing_notices.py`; chybí-li soubor, e-mail se nepošle a zapíše se chyba (test).
- `notify_downgraded_to_free(db, workspace_id: UUID, *, mailer, now: datetime) -> bool`, jednou na předplatné.

- [ ] **Krok 1: failing testy:** `test_confirmation_attaches_terms_pdf_for_version` (příloha `portfyl-podminky-<verze>-cs.pdf`, MIME `application/pdf`); `test_confirmation_contains_phone_and_online_withdrawal_sentence`; `test_confirmation_consent_time_never_dash` (bez auditu se e-mail pozdrží a zkusí znovu v `retry_failed_contract_confirmations`, nikdy neodejde s „-“); `test_downgrade_to_free_sends_once`.
- [ ] **Krok 2:** FAIL. **Krok 3:** implementace + všech 9 jazyků v `locales/`. **Krok 4:** testy zelené.
- [ ] **Krok 5:** `CHECK.md` 2.3 rozšířit o kontrolu přílohy; nový bod 8.8 „E-mail po přepnutí na Free“. Commit.

### Úloha T2.4: Rezerva u tlačítka pro odstoupení (bod 9)

**Soubory:** `backend/billing_config.py`, `backend/tests/test_withdrawal_availability.py`.

- [ ] Failing testy `test_button_stays_three_days_after_latest_zone_deadline` a `test_legal_deadline_unchanged` (`withdrawal_last_day` vrací stejné datum jako dnes).
- [ ] Přidat `WITHDRAWAL_BUTTON_BUFFER = timedelta(days=3)` a použít ho jen v `withdrawal_open`, ne ve `withdrawal_ends_at`, které se ukazuje zákazníkovi.
- [ ] Testy zelené (`test_withdrawal_*`, `test_billing_withdrawal_legal.py`). Commit.

---

## V3 Platby II, zkušební období, cookies, Sentry (šest úloh paralelně)

Vlastnictví ve V3: `routers/billing.py` = T3.1; překlady frontendu = T3.2; ostatní bez sdílených souborů.

### Úloha T3.1: Odstoupení přes podporu Link (bod 4)

**Soubory:** `backend/routers/billing.py` (`RELEVANT_EVENT_PREFIXES` + `"charge."`), `backend/billing_sync.py`, `backend/tests/test_link_refund_webhook.py`.

**Rozhraní:** spotřebovává `record_evidence` (T2.1) a e-mail `withdrawal_confirmed` (existuje).

- [ ] Failing testy: `test_full_refund_from_link_records_withdrawal_and_mails` (plná refundace v 14denní lhůtě → `legal_evidence` `withdrawal` + `refund`, e-mail jednou); `test_partial_refund_records_refund_only`; `test_refund_for_deleted_workspace_is_recorded_without_mail`; `test_duplicate_event_is_idempotent`. `charge.dispute.*` se jen zaloguje.
- [ ] Implementace, testy zelené, `CHECK.md` 3.10 „Odstoupení přes podporu Link se propíše do Portfylu“ (Stripe test režim, refundace z dashboardu). Commit.

### Úloha T3.2: Texty zkušebního období, odmítnutí a PEG (body 14, 15, 16)

**Soubory:** `frontend/src/pages/welcomeCopy.js`, 4 srovnávací stránky (`grep -rln "porovnani-portfyl-vs\|alternativy-ke-snowball" frontend/src`), `frontend/src/lib/trial.js`, `frontend/src/components/StockDetail.jsx` (jen řádek s nápovědou PEG), `frontend/src/i18n/messages/*.js`; u změněných obsahových stránek zvýšit `lastmod`.

- [ ] Vitest: `welcomeCopy.test.js::trial_line_mentions_once_per_person_and_no_card` pro všechny jazyky; `trial.test.js::withheld_message_points_to_support`.
- [ ] Hláška o odmítnutí: „Pokud jde o omyl, napište na support@portfyl.com, posoudí to člověk.“ v 9 jazycích.
- [ ] PEG nápověda (mění se tady, protože úloha vlastní překlady): místo „may be undervalued / overvalued“ neutrálně „nižší hodnota znamená nižší cenu vzhledem k očekávanému růstu“.
- [ ] `npm test`, `npm run test:cloud`, `npm run build:cloud`. Commit.

### Úloha T3.3: Zkušební období v backendu (body 17, 18)

**Soubory:** `backend/trials.py` (`IP_TRIAL_LIMIT = 5`), `backend/firebase_unverified_cleanup.py` (`UNVERIFIED_ACCOUNT_RETENTION = timedelta(days=14)`), `backend/legal_acceptance.py` (`PENDING_ACCEPTANCE_MAX_AGE_DAYS = 14`), testy `test_trials.py`, `test_firebase_unverified_cleanup.py`.

- [ ] Upravit testy na nové hodnoty (pátá registrace z jedné IP projde, šestá ne; účet 15 dní starý se maže, 13 dní ne), FAIL, změna konstant, PASS. Commit.

### Úloha T3.4: Zapnutí úklidu neověřených účtů (bod 18, needs_user)

**Soubory:** `deploy/cloudrun.md`, `CHECK.md`.

- [ ] Do `CHECK.md` bod 4.9: spustit s `PORTFYL_FIREBASE_UNVERIFIED_CLEANUP=dry_run`, přečíst počet v logu, po souhlasu majitele nastavit `on` (`gcloud run services update`). Změna v produkci jen po výslovném souhlasu.

### Úloha T3.5: Skript Google až po kliknutí a záznam souhlasu (body 27, 28, 29)

**Soubory:** `frontend/src/components/auth/GoogleSignInButton.jsx` + test, `frontend/src/components/DataPrivacySettings.jsx` (ř. ~394), `frontend/src/auth/firebase.js`, `frontend/src/analytics/consent.js` + test.

**Rozhraní:** `setAnalyticsConsent(consent, opts)` zapíše hodnotu `"<accepted|rejected>.<verze>.<unix čas>"`; `getAnalyticsConsent()` vrací `{ value, version, at }` a starý formát čte jako platný bez verze. Konstanta `ANALYTICS_CONSENT_VERSION = "2026-12-19"`.

- [ ] Vitest: `GoogleSignInButton.test.jsx::does_not_load_script_on_hover` (pointerenter nevolá `prepareGoogleSignIn`), `::loads_and_opens_popup_on_click`; `DataPrivacySettings.test.jsx::password_user_never_loads_google_script`; `consent.test.js::stores_version_and_timestamp`, `::reads_legacy_value`.
- [ ] Pozor na pravidlo popupu: prohlížeč povolí popup jen během aktivace kliknutím. Ověřit v Playwrightu na `http://localhost:5173/login`, že se popup Google po kliknutí otevře; pokud ne, druhé kliknutí po načtení s hláškou „Pokračovat přes Google“ (bez nových překladů ve V3 použít existující řetězec, nebo text doplnit ve V4 v T4.3).
- [ ] PostHog profil (bod 29): zjistit, jestli PostHog EU umí nastavit dobu uchování osob; výsledek zapsat do `CHECK.md` jako nový bod a zásady (T1.2) uvedou skutečnou dobu.
- [ ] `npm test`, `npm run test:cloud`, `npm run build:cloud`. Commit.

### Úloha T3.6: Sentry bez `portfolio_id`, Stripe události 90 dní, beta pozvánky 30 dní (body 32, 29, 34)

**Soubory:** `backend/error_monitoring.py` (`_scrub_request`), `frontend/src/errorMonitoring.js`, `backend/retention.py` (`purge_stripe_events` 180 → 90 dní, i pro stavy `received`/`failed`/`quarantined`; `purge_beta_invites` 90 → 30 dní), testy `test_retention.py`, `test_data_retention.py`, `errorMonitoring.test.js`, nový `backend/tests/test_error_monitoring_scrub.py`.

- [ ] Failing testy: query string `?portfolio_id=<uuid>&x=1` → v události `portfolio_id=[Filtered]`; totéž ve frontendu pro `request.url` a breadcrumbs; retence 90 a 30 dní.
- [ ] Implementace, testy zelené. Jednorázové smazání všech beta pozvánek po spuštění veřejné registrace = nový bod `CHECK.md`. Commit.

---

## V4 Upgrade, hodnocení analytiků, doporučovací program (tři úlohy paralelně)

Vlastnictví ve V4: `routers/billing.py` + `account_deletion.py` = T4.1; překlady = T4.3; migrace žádná.

### Úloha T4.1: Lhůta při upgradu (bod 5)

**Soubory:** `backend/routers/billing.py` (`change_plan`, `withdrawal_preview`, `withdraw_from_contract`), `backend/account_deletion.py` (`_refund_subscription_payments`), `backend/billing_sync.py`, nový `backend/tests/test_upgrade_withdrawal.py`.

**Rozhraní:** okno odstoupení se počítá od `ordered_at` posledního upgradu (audit změny tarifu směrem nahoru), ne od vzniku předplatného; odstoupení v tomto okně vrátí jen platby od upgradu a vrátí předplatné na původní tarif (ne zrušení).

- [ ] Failing testy: `test_upgrade_opens_new_window_from_upgrade_order`; `test_withdraw_after_upgrade_refunds_only_upgrade_invoice` (původní faktura 599 zůstane, vrátí se jen platba za vyšší tarif); `test_withdraw_after_upgrade_returns_to_previous_plan`; `test_downgrade_opens_no_window`; `test_delete_account_in_upgrade_window_refunds_upgrade_only`.
- [ ] Implementace; `WithdrawDialog` měnit jen pokud se změní částka nebo text (nové překlady přesunout do T4.3). `CHECK.md` 3.11 (Stripe test režim: upgrade, odstoupení, kontrola refundace). Commit.

### Úloha T4.2: Hodnocení analytiků a férová cena v cloudu (body 13, 14; po rozhodnutí majitele)

**Soubory:** `backend/routers/market.py` (`_build_valuation` a sestavení odpovědi kolem ř. 1083–1084 a 1643), `backend/edition.py` (nová schopnost `analyst_ratings`, jen `local`), `frontend/src/components/StockDetail.jsx` (karta „Analyst Rating“, cílové ceny, zvýraznění potenciálu; řádek PEG nechat T3.2), `frontend/src/components/stock/StockValuationTab.jsx`, testy `test_market.py`, `StockDetail.test.jsx`.

- [ ] Failing testy: `test_cloud_response_has_no_analyst_or_valuation` (cloud: klíče `analyst`, `analyst_estimates*`, `valuation` chybí, data o doporučeních se nestahují); `test_local_keeps_analyst`; Vitest: v cloudu se karta nevykreslí.
- [ ] Implementace přes registr schopností (`backend/edition.py`, `/api/capabilities`), ne přes podmínky ve sdílených komponentách.
- [ ] portfyl.com: `grep -rn "analyst" frontend/src/demo frontend/src/components/showcase frontend/src/components/landing frontend/src/seo` a odstranit i z ukázek; snímky v `frontend/public/landing/*.webp` s kartou vyjmenovat ve zprávě.
- [ ] `CHECK.md` 4.8 doplnit: v cloudu karta není. Commit.

### Úloha T4.3: Doporučovací program (body 21–26)

**Soubory:** `backend/referrals.py` (`mark_qualified_if_paid`, `process_pending_rewards`, `register_referral`, `get_or_create_code`, `_guard_reason`, `referral_counts`), `backend/trials.py` (`_reject_referral_on_broker_match`), `frontend/src/components/settings/ReferralCard.jsx` + test, `frontend/src/i18n/messages/*.js`, testy `test_referrals.py`, `test_referral_revocation.py`, `test_referral_credit.py`.

**Rozhraní:** odměna vznikne až `WITHDRAWAL_DAYS` + 1 den po první zaplacené faktuře, pokud nebyla vrácena; `referral_counts` vrací nově i `not_eligible` (počet, bez důvodu a identity); kód přestane číst i psát `email_fingerprint` (sloupec zůstává do V5); IP otisk se u doporučení nepoužívá.

- [ ] Failing testy: `test_reward_waits_for_withdrawal_window`; `test_refund_inside_window_never_rewards`; `test_rejected_referral_counted_as_not_eligible`; `test_email_fingerprint_not_written`; `test_ip_match_does_not_reject_referral`. Vitest `ReferralCard.test.jsx::shows_disclosure_hint_next_to_copy` (text „Při sdílení uveď, že za doporučení dostaneš odměnu.“), odkaz „Nahlásit klamavé šíření“ (`mailto:support@portfyl.com`); odměna se popisuje jako „měsíc Pro zdarma“, nikde „−100 %“.
- [ ] Implementace, testy zelené, `npm test`, `npm run test:cloud`. Body doporučování v `CHECK.md` doplnit o čekání 14 dní. Commit.

---

## V5 Úklid, logy, zveřejnění (postupně)

### Úloha T5.1: Smazat sloupec `referral_codes.email_fingerprint`

**Soubory:** `backend/alembic/versions/0040_drop_referral_email_fingerprint.py`, `backend/models.py`, `backend/database.py` (`EXPECTED_ALEMBIC_HEAD = "0040_drop_referral_email_fingerprint"`).

- [ ] Až běží v produkci kód z T4.3 (sloupec nečte). Migrace `DROP COLUMN IF EXISTS`; test v `tests/postgres/`, že sloupec neexistuje; `alembic heads` = konstanta. Commit.

### Úloha T5.2: Logy do EU (bod 35, souhlas majitele)

**Soubory:** `deploy/cloudrun.md`, `CHECK.md`.

- [ ] Popsat a po souhlasu provést: nový bucket v `europe-west1` s uchováním 30 dní a přesměrování sinku `_Default` do něj; ověřit v Logs Explorer, že nové záznamy jsou v EU bucketu.

### Úloha T5.3: Zveřejnění textů

**Soubory:** `backend/legal_acceptance.py` (`LEGAL_TERMS_VERSION`, `LEGAL_PRIVACY_VERSION` na datum vydání), `backend/legal_docs/*.pdf` (znovu skriptem z T2.3), `CHECK.md` 5.4.

- [ ] Jen po podpisu advokáta (CHECK 5.3) a doplnění telefonu. Testy, které čtou verzi, zelené. Commit.

### Úloha T5.4: Závěrečné ověření

- [ ] Sloučit všechny větve, `python -m pytest tests/ -q`, PostgreSQL sada, `npm test`, `npm run test:cloud`, `npm run build`, `npm run build:cloud`, `python scripts/build_obsidian_architecture.py --verify`, `npm run check:legal`.
- [ ] Ve zprávě vyjmenovat body `CHECK.md`, které zbývá provést ručně.
