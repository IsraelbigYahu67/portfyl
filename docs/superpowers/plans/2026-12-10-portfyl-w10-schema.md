---
plan_format: 1
title: "Portfyl W10: schéma pro e-mailová upozornění, zpětnou vazbu a lifecycle e-maily (migrace 0036)"
status: done
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
branch: worktree-agent-a04c3aed01f9af0c6
phases:
  - name: "Migrace 0036_w10_notifications_feedback, modely, EXPECTED_ALEMBIC_HEAD"
    status: done
  - name: "Mazání účtu a pracovního prostoru, retence a export (dokumentace)"
    status: done
  - name: "Testy: rychlá sada a PostgreSQL sada (RLS, unikátnost, kaskáda, mazání)"
    status: done
  - name: "Matice izolace tenantů a inventář zpracování osobních údajů"
    status: done
needs_user:
  - "Před nasazením čehokoli, co tyto tabulky používá (nastavení e-mailů 182, zpětná vazba 185, lifecycle e-maily 192), spustit migrační Job (deploy/run-migrations.ps1) proti Neonu a ověřit, že alembic_version = 0036_w10_notifications_feedback. Claude migraci proti Neonu nespouští."
  - "Zkontrolovat a případně doplnit znění zásad ochrany osobních údajů: uchovává se text zpětné vazby (až 2000 znaků, kategorie, cesta stránky, uživatel a pracovní prostor), maže se s pracovním prostorem; doba uchování zpětné vazby (zatím po dobu existence účtu) a právní základ lifecycle e-mailů (zatím jen opt-in)."
---
# Portfyl W10: schéma pro 182, 185 a 192

Zdroj: roadmapa [[2026-12-03-portfyl-vibe-gaps-roadmap]], sekce W10 (položky
182 nastavení e-mailových upozornění, 185 zpětná vazba v aplikaci, 192
lifecycle e-maily). Tato vlna dělá **jen schéma**: migraci, modely, napojení na
mazání a testy. Routery, UI a odesílání e-mailů staví další vlna proti
smlouvě níže. Hub: [[Database and migrations]] · [[Tenancy and RLS]].

## Číslování migrace

Poslední migrace v `main` je `0035_money_numeric_shadow`. W4 si pro další
peněžní vlny rezervoval 0036 a 0037 (přechod `Float` na `Numeric`, vlny 2 a 3),
ale nejsou zahájené. Tahle migrace proto dostává **0036** a ty peněžní se při
zahájení přečíslují (následují za touto: 0037, 0038) a jejich `down_revision`
se přepíše na `0036_w10_notifications_feedback`. Do té doby je v repozitáři
právě jedna hlava.

## Tabulky (smlouva pro další vlnu)

| Tabulka | Rozsah | Klíč | Sloupce |
|---|---|---|---|
| `email_preferences` | uživatel (globální, bez `workspace_id`) | `id` UUID PK, `user_id` UNIQUE | `lifecycle_emails` bool NOT NULL default false, `product_updates` bool NOT NULL default false, `updated_at` |
| `feedback_messages` | tenant (pracovní prostor), forced RLS | `id` integer PK, `public_id` UUID | `workspace_id`, `user_id`, `category`, `message`, `page_path`, `status`, `created_at` |
| `lifecycle_email_log` | uživatel (globální) | `id` UUID PK, UNIQUE (`user_id`, `kind`, `period_key`) | `user_id`, `kind`, `period_key`, `sent_at` |

Chybějící řádek v `email_preferences` znamená obě hodnoty false (opt-in).
Fakturační, bezpečnostní a účetní zprávy jsou povinné a nepřepínatelné, proto
pro ně nejsou sloupce.

## RLS: rozhodnutí podle stávajících tabulek

V repozitáři existují dva vzory pro tabulky vázané na uživatele:

1. `user_settings` a `memberships` mají forced RLS podle `portfyl.user_id`
   (0002). Čtou je jen požadavky s uživatelským kontextem.
2. `users`, `auth_sessions`, `terms_acceptances` a `referral_*` (0029, 0030)
   jsou **bez RLS**, kontrolou je predikát `user_id` v aplikaci a nejužší
   možná oprávnění. Důvod u referralů: řádek zapisují kontexty, které nepatří
   žádnému uživateli (Stripe webhook, job).

**`email_preferences` a `lifecycle_email_log` jdou podle vzoru 2 (bez RLS).**
Lifecycle job projde všechny uživatele a čte jejich předvolby a zapisuje log
bez uživatelského kontextu, a odhlášení z e-mailu jedním kliknutím (zákonný
požadavek na marketingové zprávy) proběhne bez přihlášené relace. Politika
podle `portfyl.user_id` by obojí zablokovala, nebo by potřebovala únikovou
cestu slabší než aplikační predikát. Ochrana je v aplikaci (predikát
`user_id` ve čtecích a zapisovacích cestách) a v grantech: `email_preferences`
dostane `SELECT, INSERT, UPDATE, DELETE`, `lifecycle_email_log` jen
`SELECT, INSERT, DELETE` (log je append-only; claim před odesláním je
`INSERT ... ON CONFLICT DO NOTHING`, při selhání odeslání se claim smaže).
Obsahují jen příznaky a názvy druhů zpráv, nikdy obsah portfolia.

**`feedback_messages` je tenant tabulka s forced RLS** (politika
`feedback_messages_tenant_policy` podle `portfyl.workspace_id`, stejně jako
`broker_requests`), protože obsahuje volný text uživatele a patří do
pracovního prostoru. Grant `SELECT, INSERT, UPDATE, DELETE` plus sekvence
`feedback_messages_id_seq`. `UPDATE` je tam kvůli změně `status` provozovatelem
a případné budoucí úpravě; API tenantovi stav měnit nedává.

## Mazání, retence, obnova ze zálohy

- Všechny cizí klíče na `users.id` a `workspaces.id` jsou `ON DELETE CASCADE`.
  Na tom stojí `deploy/reapply-erasures.py` (po obnově ze zálohy znovu smaže
  vymazané účty). PostgreSQL test hlídá, že žádný z nových cizích klíčů
  kaskádu neztratí.
- `account_deletion._erase_workspace` navíc maže výslovně, aby kaskáda
  nezávisela na backendu (SQLite v rychlé sadě nevynucuje cizí klíče):
  `feedback_messages` pracovního prostoru vždy, `email_preferences` a
  `lifecycle_email_log` uživatele, když s posledním prostorem mizí i účet.
- Retence: zpětná vazba a předvolby se drží po dobu existence účtu a mizí
  s ním; automatické časové mazání se nezavádí, dokud provozovatel nerozhodne
  o lhůtě (viz `needs_user`). `data_retention.py` se nemění; tabulky nejsou
  v jeho kategoriích. `erasure_records` se nemění (nenese žádný z nových údajů).
- Export dat (čl. 15 a 20 GDPR) o `feedback_messages` a `email_preferences`
  zatím neví: patří do další vlny spolu s routerem zpětné vazby (zvýšení
  `EXPORT_SCHEMA_VERSION` v `workspace_export.py`).

## Fáze

1. **Migrace a modely.** `backend/alembic/versions/0036_w10_notifications_feedback.py`
   (jen nové tabulky, bez zásahu do stávajících, bezpečné při běžících starých
   instancích Cloud Run), `models.py` (`EmailPreference`, `FeedbackMessage`,
   `LifecycleEmailLog`), `EXPECTED_ALEMBIC_HEAD`.
2. **Mazání.** Úprava `account_deletion._erase_workspace`, test v
   `tests/test_account_deletion.py`.
3. **Testy.** Rychlá sada (modely, omezení, mazání) a
   `tests/postgres/test_w10_notifications_feedback.py` (RLS Alice/Bob,
   unikátnost logu, kaskáda s uživatelem, smazání účtu maže zpětnou vazbu,
   přesné granty, kaskády cizích klíčů), plus `feedback_messages` v
   `RLS_TABLES`, `WORKSPACE_SCOPED_TABLES` a v seedu matice.
4. **Dokumentace.** Řádky v `docs/security/tenant-isolation-matrix.md` a
   `docs/compliance/data-processing-inventory.md`.
