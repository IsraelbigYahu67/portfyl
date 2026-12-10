---
plan_format: 1
title: "Portfyl W10 (182): nastavení e-mailových upozornění"
status: done
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
phases:
  - name: "Backend: GET a PUT /api/settings/email-preferences + testy"
    status: done
  - name: "Frontend: sekce E-mailová upozornění v Nastavení + překlady + testy"
    status: done
  - name: "Ověření (rychlá sada, Vitest, buildy) a CHECK.md položky pro integrátora"
    status: done
needs_user:
  - "Rozhodnout, zda lifecycle e-maily zůstanou jen na výslovný souhlas (opt-in, výchozí vypnuto, jak je teď) a kde se souhlas nabízí (jen v Nastavení, nebo i při registraci / v onboardingu)."
  - "Schválit právní znění popisků přepínačů a seznamu povinných zpráv (bezpečnostní, fakturační a účetní oznámení se posílají vždy) a jejich souladu se zásadami ochrany osobních údajů."
  - "Před nasazením spustit migrační Job (migrace 0036 z plánu W10 schéma) proti Neonu; Claude to nedělá."
---
# Portfyl W10, položka 182: nastavení e-mailových upozornění

Schéma (`email_preferences`) je hotové v plánu [[2026-12-10-portfyl-w10-schema]].
Tato práce staví API a UI. Neodesílá žádné e-maily a nedělá odhlášení jedním
kliknutím (to je položka 192, jiný agent). Hub: [[Auth]] · [[Tenancy and RLS]].

## Smlouva

- Tabulka `email_preferences` je uživatelská, **bez RLS**: každý dotaz musí
  v kódu filtrovat `user_id = přihlášený uživatel`. Chybějící řádek znamená
  obě hodnoty false (opt-in); uložení je upsert.
- `GET /api/settings/email-preferences` -> `{ "lifecycle_emails": bool,
  "product_updates": bool }`. Čtení nic nezapisuje.
- `PUT /api/settings/email-preferences`, tělo přesně tyto dvě pole typu bool
  (`extra="forbid"`, `StrictBool`, obě povinná), odpověď stejná jako GET.
  Idempotentní. CSRF hlídá `csrf_guard` na routeru `settings`.
- Auditní záznam `settings.email_preferences.updated` s hodnotami `old` a
  `new` (jen bool příznaky, žádný e-mail). Při žádné změně se nezapisuje
  (PUT je idempotentní, audit nesmí růst při opakování).
- Povinné zprávy (bezpečnostní, fakturační, účetní) se nepřepínají; UI je
  ukáže jako informativní seznam bez přepínače.
- Endpointy jsou synchronní `def` (žádná DB práce na event loopu).

## Fáze

1. **Backend (testy první).** `backend/routers/settings.py`: dva endpointy;
   `backend/tests/test_email_preferences.py`: výchozí false, upsert,
   izolace dvou uživatelů, 401 bez relace, 403 bez CSRF, audit, neznámá pole
   a ne-bool hodnoty odmítnuty (422), idempotence.
2. **Frontend.** `frontend/src/components/settings/EmailNotificationsCard.jsx`
   (dva přepínače, stav ukládání, chyba, seznam povinných zpráv), vložená do
   sekce Oznámení v `Settings.jsx`; funkce `fetchEmailPreferences` a
   `updateEmailPreferences` v `api.js`; texty ve všech osmi slovnících
   (`cs de es fr it nl pl pt`); Vitest.
3. **Ověření.** `pytest tests/ --ignore=tests/postgres`, `npm test`,
   `npm run test:cloud`, `npm run build`, `npm run build:cloud`.

## Mimo rozsah (předává se integrátorovi)

- Export dat o `email_preferences` v `workspace_export.py` (zvýšení
  `EXPORT_SCHEMA_VERSION`).
- Odesílání lifecycle e-mailů a odhlášení jedním kliknutím (192).
