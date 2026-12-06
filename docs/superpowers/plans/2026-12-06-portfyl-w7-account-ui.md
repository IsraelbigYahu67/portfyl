---
plan_format: 1
title: "W7 Účet a přihlášení v UI (kódová část)"
project: portfyl
status: in-progress
created: 2026-12-06
approved: 2026-12-06
updated: 2026-12-06
branch: wave/w7-account-ui
spec: 2026-12-03-portfyl-vibe-gaps-roadmap.md
phases:
  - name: "F1 Heslo: zobrazit heslo (155) a chyby u pole + aria-invalid (149)"
    status: done
  - name: "F2 Návrat na původní stránku po přihlášení (154)"
    status: done
  - name: "F3 Změna hesla a e-mailu v Nastavení s re-autentizací (153)"
    status: done
  - name: "F4 Dialog smazání: zálohy a zpracovatelé (187)"
    status: done
  - name: "F5 Export účtu: billing, sessions, e-mail a CSV (96, 186)"
    status: done
  - name: "F6 Ochrana proti souběžné úpravě poznámky (152)"
    status: done
  - name: "F7 Undo smazání transakce bez migrace (150)"
    status: done
needs_user:
  - "Ověřit v reálném prostředí (Firebase test účet): změna hesla a e-mailu končí funkčním přihlášením; odkaz verifyAndChangeEmail musí vést na /auth/action (nastavení akční URL už existuje)."
  - "Spustit backend/tests/postgres (integrátor): tato větev ho nespouští."
---

# W7 Účet a přihlášení v UI: kódová část

Zdroj: roadmapa `2026-12-03-portfyl-vibe-gaps-roadmap.md`, sekce W7; texty
nálezů v `docs/research/2026-12-03-portfyl-audit-vibe-gaps.md`.

## Mimo rozsah (nutí konzoli, migraci nebo novou závislost)

- 16, 19: nastavení Firebase / konzole (ověření "email enumeration
  protection" a limitů hádání hesla).
- 17, 156: MFA vyžaduje Firebase Identity Platform.
- 188: předvolby na účtu; nebylo v zadaném výčtu, vyžaduje návrh schématu
  `workspace_settings` (nechat na další vlnu).
- Passkeys (součást 155): nová závislost / Identity Platform, později.

## Rozhodnutí

- **Heslo (153):** Firebase klient se po výměně session zahazuje
  (`inMemoryPersistence`), proto `changePasswordWithReauth` přihlásí s
  aktuálním heslem, zavolá `updatePassword`, získá nový ID token a odhlásí
  Firebase klienta. Hotový token se pošle na `/auth/session`, které už umí
  detekovat změnu hesla (revokace všech starých relací, audit
  `auth.password_changed`, oznámení e-mailem) a vydá novou relaci tomuto
  prohlížeči. Žádná změna backendu.
- **E-mail (153):** `verifyBeforeUpdateEmail` (Firebase pošle odkaz na nový
  e-mail, starý dostane upozornění s odkazem pro vrácení; ten už
  `/auth/action` zpracovává). `/auth/action` dostane režim
  `verifyAndChangeEmail`. Backend dnes při jiném e-mailu u stejného UID
  odpoví 401, takže po změně by se uživatel nepřihlásil: `_provision_identity`
  přijme změnu e-mailu pro stejné UID jen když je ověřená a nová adresa není
  u jiného uživatele; zapíše audit `auth.email_changed` a ukončí ostatní
  relace.
- **Google účty** nemají heslo ani e-mail spravovaný v Portfylu: formulář
  vysvětlí, že jde o účet Google (provider není v `/auth/me`).
- **Návrat (154):** `?next=` s validací (jen relativní cesta aplikace, žádné
  `//`, žádné veřejné auth cesty); používá ho tvrdý redirect z `api.js`,
  redirect z AuthGate i Login (heslo i Google).
- **Souběh (152):** jen tam, kde `updated_at` existuje: `TradeNote`.
  `PUT /notes/transaction/{id}` přijme volitelné `expected_updated_at`;
  nesouhlasí-li, 409 `edit_conflict`. Transakce `updated_at` nemají.
- **Undo (150):** bez migrace jen klientské: po smazání ruční transakce
  toast s akcí "Vrátit zpět", který ji znovu vytvoří přes POST (+ znovu
  uloží poznámku). Smazat lze jen ruční transakce, takže se neztratí žádná
  zdrojová metadata.
- **Export (96/186):** schema_version 10: `account` (e-mail, jméno, časy),
  `billing` (předplatné bez Stripe tajemství), `sessions` (prohlížeč, OS,
  země, časy). `?format=csv` vrací ZIP s CSV po tabulkách (stdlib
  `zipfile`, ochrana proti injekci vzorců).

## Postup (TDD; každá fáze samostatný commit)

F1: `components/auth/PasswordField.jsx` + `FieldError`; Login, Register,
reset hesla, formulář změny hesla; testy.
F2: `lib/postLoginRedirect.js` + testy; api.js, App.jsx, Login.jsx.
F3: firebase.js funkce + test; backend e-mail sync + test; AuthAction;
`components/settings/AccountCredentialsCard.jsx` v sekci Security; i18n.
F4: dva body v dialogu; i18n; test.
F5: `workspace_export.py` + `routers/account.py` + test; tlačítko CSV.
F6: `routers/notes.py` + TradeNoteModal + testy.
F7: Transactions.jsx + Toast akce + test.

Po každé fázi: příslušné testy; na konci celé sady (backend bez postgres,
`npm test`, `npm run test:cloud`, obě buildy), `build_obsidian_architecture.py`.

## Hotspoty, kterých se nedotýkáme

`backend/alembic/versions/`, `EXPECTED_ALEMBIC_HEAD`, `requirements*`,
`frontend/package.json`, `ci.yml`, `deploy/cloudrun.md`.

## Výsledek (2026-12-06)

Hotovo v kódu a testech (větev `wave/w7-account-ui`): 155, 149, 154, 153,
187, 96/186, 152, 150. Plán zůstává `in-progress`, dokud integrátor
nespustí `backend/tests/postgres` a někdo neověří změnu hesla a e-mailu na
skutečném Firebase účtu (viz `needs_user`).

Odchylky od původního návrhu:

- 152 chrání jen poznámky k transakcím (jediný editovatelný záznam s
  existujícím `updated_at`); ostatní editace (transakce, portfolia,
  watchlisty) `updated_at` nemají, takže by chtěly migraci.
- 150 vrací smazanou transakci novým vytvořením (nové id) i s poznámkou;
  smazat jde jen ruční transakce.
- Dialog smazání uvádí zálohy "až 7 dní" podle zásad ochrany osobních
  údajů (`docs/legal/zasady-ochrany-osobnich-udaju-cs.md`, tabulka
  uchování); ověřená retence Neonu v ops dokumentu je kratší (6 h), takže text
  je konzervativní horní mez.
- Změna e-mailu nepřepisuje e-mail zákazníka ve Stripe ani otisky triálu.
