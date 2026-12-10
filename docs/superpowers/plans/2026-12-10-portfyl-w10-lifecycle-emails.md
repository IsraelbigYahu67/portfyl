---
plan_format: 1
title: "Portfyl W10: lifecycle e-maily (roadmapa 192): uvítání, nabídka importu, konec zkušební doby"
status: in-progress
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
branch: worktree-agent-adaf64cec71339c6b
phases:
  - name: "Texty e-mailů: tři druhy v katalogu, 9 jazyků, patička s identifikací odesílatele"
    status: done
  - name: "Podpis a ověření odkazu pro odhlášení (HMAC), veřejná cesta /api/email/unsubscribe"
    status: done
  - name: "Průchod jobu lifecycle_emails, endpoint Cloud Scheduleru, operations.json, heartbeat"
    status: done
  - name: "Testy (způsobilost, idempotence, claim, strop, vypnuto, token, veřejná cesta) a dokumentace"
    status: done
needs_user:
  - "Rozhodnout s právníkem právní základ lifecycle e-mailů (ePrivacy / zákon č. 480/2004 Sb. § 7, GDPR): kód počítá jen s výslovným souhlasem (opt-in), tedy `email_preferences.lifecycle_emails = true`; bez řádku se nic neposílá. Případný jiný základ (oprávněný zájem u uvítacího e-mailu) by znamenal změnu kódu i textů zásad."
  - "Nechat schválit znění tří e-mailů ve všech 9 jazycích rodilými mluvčími (cs, en, de, fr, es, it, pt, pl, nl). Texty psal Claude, nejsou revidované."
  - "Vytvořit Cloud Scheduler job `portfyl-lifecycle-emails` podle deploy/operations.json (POST /internal/jobs/lifecycle_emails, OIDC účet portfyl-scheduler), stejně jako ostatní joby; Claude Cloud Scheduler nezakládá."
  - "Jazyk příjemce se zatím na serveru neukládá: bez nastavení `email_language` v pracovním prostoru jde e-mail anglicky. Rozhodnout s agentem položky 182 (nastavení e-mailů), kam se jazyk uloží (např. při přihlášení z frontendu)."
  - "Až po výše uvedeném nastavit PORTFYL_LIFECYCLE_EMAILS_ENABLED=1 (výchozí je vypnuto), nejdřív na stagingu s vlastní adresou (viz CHECK.md)."
---
# Portfyl W10: lifecycle e-maily (roadmapa 192)

Schéma (`email_preferences`, `lifecycle_email_log`) dodala vlna
[[2026-12-10-portfyl-w10-schema]]. Tato vlna staví odesílání a odhlášení.
Přepínač v Nastavení (položka 182) tu **není**: staví ho jiný agent. Hub:
[[Jobs and Cloud Scheduler]] · [[Auth and sessions]] · [[Emails]].

## Co se posílá

| Druh (`EmailKind`) | Kdy | Podmínka |
|---|---|---|
| `welcome_tips` | jednou, 1 až 3 dny po registraci | nic dalšího; jeden krátký e-mail se třemi tipy |
| `import_nudge` | jednou, 3 až 7 dní po registraci | pracovní prostor stále nemá žádnou transakci (demo data se nepočítají) |
| `trial_ending` | jednou za zkušební dobu, když do konce zbývají nejvýše 2 dny | pracovní prostor je stále na Portfyl zkušební době (`resolve_entitlements` vrací `source == "trial"`, takže živé předplatné vyhrává) |

Příjemce musí splnit všechno najednou: `lifecycle_emails = true` (chybějící
řádek = false), ověřená adresa (`email_verified_at`), účet nezablokovaný
(`disabled_at` prázdné), pracovní prostor nearchivovaný, příjemce je jeho
aktivní vlastník (`owner`). Jen cloudová edice; v lokální edici průchod nedělá
nic. Okna jsou ohraničená, takže zapnutí přepínače nikoho nezasype
zpožděnými zprávami o starém účtu.

## Idempotence a selhání

1. `INSERT INTO lifecycle_email_log ... ON CONFLICT (user_id, kind, period_key)
   DO NOTHING`; odesílá se jen při `rowcount == 1`. `period_key` je `once`
   (uvítání, nabídka importu) nebo `trial-<public_id zkušební doby>`.
2. Claim se potvrdí (commit) **před** odesláním, spojení se vrátí do poolu,
   pak jde jediné odchozí volání (`send_account_notice`, 5 s).
3. Selže-li odeslání, claim se smaže (tabulka má DELETE, nemá UPDATE) a další
   běh to zkusí znovu, dokud okno platí. Okno je zároveň "dead letter": zpráva,
   která nešla odeslat po celou dobu okna, se přestane zkoušet.
4. Spadne-li proces mezi claimem a odesláním, zpráva se neodešle (nejvýše
   jednou). To je záměr: raději žádný e-mail než dva.
5. Strop na běh: `PORTFYL_LIFECYCLE_EMAILS_MAX_PER_RUN` (výchozí 200). Počítají
   se pokusy; po dosažení stropu běh skončí a zbytek dostane další běh.
6. Selžou-li **všechny** pokusy běhu (výpadek poskytovatele), průchod skončí
   chybou, heartbeat zůstane starý a Scheduler zkusí znovu. Jednotlivá
   odmítnutá adresa běh neshodí.

## Odhlášení jedním kliknutím

* Token: `base64url(user_id) + "." + base64url(HMAC-SHA256(klíč, "lifecycle-unsubscribe-v1" + user_id))`.
  Klíč je existující `PORTFYL_ACCOUNT_FINGERPRINT_KEY` (v cloudu už nastavený,
  min. 32 znaků; nová povinná proměnná nevzniká). Token nevyprší (odkaz v
  starém e-mailu musí fungovat), ale nejde padělat ani přenést na jiného
  uživatele. Bez klíče se neodesílá nic (fail closed).
* `GET /api/email/unsubscribe?token=...` jen ukáže stránku s tlačítkem
  (nic nemění, takže předčítání odkazu poštovním klientem neodhlásí nikoho).
  `POST` se stejným URL (tlačítko na stránce, nebo RFC 8058 `List-Unsubscribe=One-Click`
  z hlavičky) nastaví `lifecycle_emails = false` jen tomu uživateli, kterého
  token jmenuje, zapíše audit `email.unsubscribed` a vrátí prostou stránku.
  Neplatný token, neexistující uživatel i opakované odhlášení dávají stejnou
  odpověď (nikdy se neprozradí, zda adresa existuje).
* Každý e-mail má hlavičky `List-Unsubscribe` (URL) a `List-Unsubscribe-Post`
  a viditelný odkaz v těle. Brevo dostává hlavičky v poli `headers`.
* Cesta je veřejná (bez relace i bez CSRF tokenu, autorizací je podpis);
  přidává se do výslovných allow-listů testů `test_auth_coverage` a
  `test_csrf_coverage` s komentářem. Žádná jiná cesta se nestává veřejnou.

## Úpravy sdílených souborů (záměrně minimální)

* `backend/main.py`: zapojení routeru odhlášení (jen cloud) a stáří heartbeatu
  `lifecycle_emails` jen při zapnutém příznaku.
* `backend/jobs.py`: jméno `lifecycle_emails` v `RECURRING_JOB_NAMES`.
* `backend/routers/internal_jobs.py`: endpoint `/internal/jobs/lifecycle_emails`.
* `backend/emails/catalog.py` + `locales/*.py`: tři druhy, patička `lifecycle`.
* `backend/emails/transport.py`, `notify.py`: volitelné `headers` (kvůli
  `List-Unsubscribe`); stávající volání beze změny.
* `deploy/operations.json`: záznam Scheduleru.
* Testy: `test_email_locales.py` (nový klíč patičky), `test_auth_coverage.py`,
  `test_csrf_coverage.py` (allow-list), `test_jobs.py`-podobný nový soubor.

## Fáze

1. Texty a katalog. 2. Token a router. 3. Průchod a napojení. 4. Testy a
dokumentace; `plans check`, rychlá sada backendu, commit na větev worktree.
