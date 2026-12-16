---
plan_format: 1
title: "Portfyl: co zbývá po nasazení 2026-12-10 (kroky pro majitele)"
status: in-progress
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-13
phases:
  - name: "F1 Kontrola nasazení a zapnutí admin panelu"
    status: todo
  - name: "F2 Cloudflare: HTTPS a www přesměrování"
    status: todo
  - name: "F3 Ruční projití CHECK.md oddílů 9 a 10"
    status: todo
  - name: "F4 Platby: Stripe test režim a brána před zapnutím"
    status: todo
  - name: "F5 Lidé: právník, rodilí mluvčí, cloudová konzole"
    status: todo
needs_user:
  - "F1: přihlásit se na app.portfyl.com, zkontrolovat nové položky v menu, zjistit své users.id a nastavit PORTFYL_ADMIN_USER_IDS v Cloud Run."
  - "F2: potvrdit Claudovi, že smí zapnout Always Use HTTPS a přesměrování www na apex v Cloudflare (nebo to udělat ručně podle CHECK.md 9.3 a 9.4)."
  - "F3: projít CHECK.md 10.1, 10.6, 10.7, 10.8, 10.12, 10.2 a 9.5, 9.6 a do řádku Stav zapsat datum a výsledek; schválit slib doby odpovědi (2 pracovní dny), znění changelogu a 7 položek roadmapy."
  - "F4: Stripe test režim, CHECK.md 8.1 až 8.7; podepsat DPA s Brevo; vyřešit licenci tržních dat (122) a revizi podmínek (87/88)."
  - "F5: právník (právní základ lifecycle e-mailů, zásady o zpětné vazbě a provozním přístupu admina), rodilí mluvčí (překlady e-mailů a tlačítka objednávky), cloudová konzole z W3 (Neon deletion protection, záloha mimo Neon, PITR, Sentry DSN, druhý kanál alertů)."
  - "Mimo fáze: 178/179 (analytika po právní revizi) a 181 (DMARC z p=none na quarantine, vypnout přepis odkazů v Brevo) čekají na majitele."
---
# Portfyl: co zbývá po nasazení 2026-12-10

**Stav:** `main` (`5807a4a`) je pushnutý a v produkci běží jako Cloud Run revize
`portfyl-00040-qmr`. Migrace `0036_w10_notifications_feedback` proběhla, `/livez`
vrací 200 a v logu nejsou chyby 5xx. Kód pro W2, W6, W9 a W10 je hotový. Zbývá
ruční ověření a rozhodnutí, která Claude za tebe udělat nemůže nebo nesmí.

Zdroje: roadmapa [[2026-12-03-portfyl-vibe-gaps-roadmap]], ruční kontroly v `CHECK.md`
(oddíly 8, 9, 10), provoz v `deploy/cloudrun.md`.

**Co zůstává vypnuté, dokud to neprojdeš:**
- Platby (`PORTFYL_BILLING_ENABLED`): až po F4.
- Lifecycle e-maily (`PORTFYL_LIFECYCLE_EMAILS_ENABLED`): až po `CHECK.md` 10.9 až 10.11.
- Admin panel: nikomu neodpoví, dokud není nastavená `PORTFYL_ADMIN_USER_IDS`.

## F1 Kontrola nasazení a zapnutí admin panelu (asi 30 minut)

1. Přihlas se na `app.portfyl.com`. V postranním menu má být **What's new** a
   **Help & contact**, v Nastavení → Oznámení karta **E-mail notifications**.
2. Admin panel (`CHECK.md` 10.3):
   1. V Neon SQL editoru: `SELECT id FROM users WHERE email = '<tvůj e-mail>';`
      a zkopíruj `id`.
   2. V Cloud Run u služby `portfyl` nastav proměnnou `PORTFYL_ADMIN_USER_IDS` na
      toto `id` (více id odděl čárkou) a nasaď novou revizi. Claude to umí, ale
      chce k tomu tvůj souhlas a tvůj e-mail.
   3. Přihlas se, v menu účtu klikni na **Admin** (`/admin`).
3. Co panel ukazuje: počty uživatelů a tarifů, seznam uživatelů se zkrácenými
   e-maily, stav naplánovaných úloh a služeb, čas do první hodnoty. Je jen ke čtení a
   každé zobrazení se zapisuje do auditu.

## F2 Cloudflare: HTTPS a www přesměrování (15 minut)

1. `CHECK.md` 9.3: zapni "Always Use HTTPS" a ověř `curl -sI http://portfyl.com/`.
2. `CHECK.md` 9.4: přesměrování `www.portfyl.com` na `portfyl.com`.
3. Veřejné `/pricing` bez Cloudflare Access (9.7) až ve chvíli, kdy má být ceník veřejný.

## F3 Ruční projití CHECK.md (1 až 2 hodiny, v tomto pořadí)

1. **10.1** migrace na Neonu (dva SQL dotazy; Claude ji spustil 2026-12-10).
2. **9.5, 9.6** dva `curl` příkazy na 404 a `immutable` cache.
3. **10.6** What's new a Help na mobilu a počítači; potvrď slib doby odpovědi
   a přečti 6 záznamů v `frontend/src/lib/changelog.js`.
4. **10.7** přepínače e-mailových upozornění.
5. **10.8** zpětná vazba a 7 položek roadmapy v `frontend/src/lib/roadmap.js`.
6. **10.12** export dat (JSON i CSV).
7. **10.2** PostgreSQL sada nad nasazenou verzí (Claude umí spustit).

U každé položky vyplň v řádku **Stav** datum, kdo a výsledek.

## F4 Platby (než zapneš `PORTFYL_BILLING_ENABLED=1`)

1. Stripe test režim: `CHECK.md` 8.1 až 8.7 (selhání platby, pozastavení, důvod
   zrušení, odstoupení, banner, ceník, downgrade). Výsledky 128, 130, 133 a 190 zapiš
   do tabulky v `deploy/cloudrun.md`.
2. Brána podle roadmapy: hotové W6, vyřešená licence 122, zrevidované 87/88, vyplněné
   89/118, podepsané DPA s Brevo (92), nasazené W1 a hotové body 39, 51, 54 z W3.

## F5 Lidé a konzole (zadej paralelně)

1. **Právník:** právní základ lifecycle e-mailů (zákon č. 480/2004 Sb. § 7),
   zásady o uchovávání zpětné vazby, zásady o provozním přístupu administrátora.
2. **Rodilí mluvčí:** `backend/emails/locales/<jazyk>.py` a texty odhlášení v
   `backend/routers/email_unsubscribe.py`; tlačítko "Objednat s povinností platby"
   v de, es, fr, it, nl, pl, pt.
3. **Cloudová konzole (W3):** Neon deletion protection, záloha mimo Neon, PITR okno,
   `SENTRY_DSN`, druhý kanál alertů.
4. **Lifecycle e-maily:** Cloud Scheduler job, zkušební běh na vlastní adresu a
   zapnutí příznaku podle `CHECK.md` 10.9 až 10.11.

## Poznámky pro Claude při navázání

- Nasazení: `deploy/cloudrun.md`, sekce "Routine redeploy", spouštět z Windows
  PowerShell 5.1 bez `2>&1` a bez `Select-Object` za `run-migrations.ps1` (stderr z
  `gcloud` skript shodí).
- Další vlny přechodu na Numeric (W4) jsou přečíslované na migrace 0038 a 0039 (0037 vzala C1, DB CHECK na konečná čísla) a čekají
  na čistou kontrolu shody a výslovný souhlas majitele před destruktivním krokem.
- W7 a W8 mají kód sloučený; zbývají ruční kontroly (Firebase, EAA audit, 375 px).

## Stav 2026-12-13: co udělal Claude

Autonomní den 2026-12-13 (plán `2026-12-13-portfyl-autonomni-den`):
- **Platby ve Stripe sandboxu (k F4):** `CHECK.md` 1.1, 2.1, 2.2, 2.4 (první polovina), 2.6, 3.3 (částečně), 3.4,
  8.1, 8.3, 8.5, 8.6, 8.7 hotové nebo částečně ověřené; 8.2 neodpovídá (rozhodnutí majitele). Odstoupení a
  refundy (3.1, 3.2, 3.5 až 3.8, 8.4) blokuje restricted klíč bez oprávnění Refunds (nová položka 1.2).
  E-maily se lokálně neověřily (Brevo).
- **Produkce, read-only:** alembic 0036, hlavičky OK, 9 Scheduler jobů OK; chybí 2 alert politiky (7.5),
  `SENTRY_DSN` není nastavený (6.4), 12.3 má 2 řádky ke smazání rozhodnutím majitele.
- **Blokace účtu:** 4.1 částečně, 4.2 a 4.3 OK; opravy `manage_beta.py revoke` čekají na sloučení.
- **Kód a plány:** W8 úkol 10 a combined view uzavřeny, audit právní aktualizace 2 (A/B), oprava 500 u portfolia
  s 1 tickerem (6.6), plán W6 označen jako hotový.
- **Nové položky v CHECK.md:** 1.2, 4.5, 4.6, 5.6, 6.4, 6.5, 6.6 a oddíl 13 (W8).

Pro majitele z toho plyne: F2 (Cloudflare) už je hotové z 2026-12-11; F4 pokračuje opravou klíče Stripe (CHECK 1.2),
rozhodnutím 8.2 a e-maily s Brevo; F5 doplňují Sentry DSN (6.4) a 2 alert politiky (7.5).

## Related

- Hub: [[Portfyl]] · [[Deploy and operations]] · [[Billing and Stripe]]
- Roadmapa: [[2026-12-03-portfyl-vibe-gaps-roadmap]]
