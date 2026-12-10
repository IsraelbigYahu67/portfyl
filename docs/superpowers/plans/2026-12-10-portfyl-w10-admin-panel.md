---
plan_format: 1
title: "Portfyl W10: admin panel jen pro čtení (195) a čas do první hodnoty (160)"
status: in-progress
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
branch: worktree-agent-afc06b74cb3296d61
phases:
  - name: "1 Přístup, audit a registrace v edici (testy první)"
    status: done
  - name: "2 Metriky z existujících tabulek (uživatelé, tarify, trialy, joby, fronty, čas do první hodnoty)"
    status: done
  - name: "3 Frontend: stránka /admin jen v cloud manifestu a položka v menu účtu"
    status: done
  - name: "4 Ověření, tenancy matice, CHECK.md položky pro hlavní relaci"
    status: done
needs_user:
  - "Spustit tests/postgres/test_admin_panel_rls.py na testovacím PostgreSQL (v této vlně nebyl kontejner k dispozici) a projít CHECK.md položky admin panelu."
  - "Nastavit PORTFYL_ADMIN_USER_IDS v Cloud Run (čárkami oddělená UUID z tabulky users, prázdné nebo nenastavené = nikdo). Bez toho panel nikomu neodpoví."
  - "Projít, co admin vidí (maskovaný e-mail, datum registrace, tarif, poslední aktivita, souhrnná čísla) a rozhodnout, zda to zapsat do zásad ochrany osobních údajů (provozní přístup administrátora k pseudonymizovaným údajům)."
  - "Rozhodnout o následných krocích mimo tuto vlnu (viz Odložené): migrace s rolí nebo SECURITY DEFINER pohledem pro rychlé součty napříč nájemci."
---
# Portfyl W10: admin panel jen pro čtení (195) a čas do první hodnoty (160)

Zdroj: [[2026-12-03-portfyl-vibe-gaps-roadmap]] sekce W10, položky 195 a 160.
Souvisí: [[Tenancy and RLS]], [[Auth and sessions]], [[Jobs]].

## Cíl

Interní stránka jen pro čtení pro provozovatele (cloud edice). Ukazuje počet
uživatelů a stránkovaný seznam (maskovaný e-mail), rozložení tarifů a stavů
předplatného, aktivní trialy, stav jobů a subsystémů, fronty a metriku
„čas do první hodnoty“ (median a p90 za 30 a 90 dní plus počet uživatelů, kteří
první hodnoty nikdy nedosáhli). Žádný analytický dodavatel, vše z vlastních tabulek.
Nikdy nezobrazuje data portfolia, obsah transakcí, tokeny brokerů, e-maily v
plné podobě ani IP adresy.

## Rozhodnutí

1. **Přístup.** Jen identity v `PORTFYL_ADMIN_USER_IDS` (UUID z `users.id`,
   oddělené čárkami; nastavení se čte při každém požadavku; neplatné položky se
   ignorují; prázdné nebo nenastavené = nikdo). Navíc musí mít uživatel
   ověřený e-mail. Každý jiný volající (nepřihlášený, nepovolený, jakákoli chyba
   kontextu) dostane **404** se stejným tělem jako neexistující adresa, nikdy 403,
   aby se panel neprozrazoval.
2. **Edice.** `edition.py` dostane `OPERATOR_SURFACES` a `operator_surface_allowed`;
   `main.py` připojí router jen když je povolen (cloud). V lokální edici cesta
   neexistuje. Panel se záměrně **nezapisuje do `/api/capabilities`** (veřejný
   endpoint by ho prozrazoval); frontend se řídí příznakem `is_admin`.
3. **Jen čtení.** Pouze `GET`. Jakákoli jiná metoda skončí 405. Žádná mutace
   kromě zápisu auditního řádku.
4. **Audit.** Každé zobrazení zapíše `admin.view.<stránka>` (`overview`, `users`,
   `health`, `first-value`) s actorem a pracovním prostorem admina. Metadata
   obsahují jen číslo stránky a velikost stránky, žádná data. Audit se commitne
   před čtením dat.
5. **RLS se nemění.** Žádná migrace, role ani SECURITY DEFINER. Napříč nájemci
   se čte přesně tím mechanismem, který používají joby (`jobs._active_workspace_ids`
   přes `portfyl.job_context` z migrace 0003, pak `portfyl.workspace_id` pro jeden
   prostor po druhém) a tabulky bez RLS (`users`, `auth_sessions`, `job_runs`,
   `stripe_events`, `erasure_records`). Data se čtou na samostatné
   `SessionLocal()` relaci, nikdy na relaci požadavku. Pro tarif konkrétního
   uživatele se přečtou jeho členství pod jeho vlastním user kontextem
   (stejný pohyb jako `account_payload` a `billing_sync.scope_to_workspace`).
   Tarif se počítá existující `resolve_entitlements` (jedna pravda o tarifu).
6. **Čas do první hodnoty.** Kohorta = pracovní prostory vytvořené v okně
   (v praxi jeden na uživatele, vznikají při registraci). Dosaženo = dřívější z
   prvního `portfolio.import.committed` v audit logu a prvního
   `broker_connections.created_at` (agregační dotaz, sloupce s šifrovaným
   tajemstvím se nikdy nenačítají). Demo data se nepočítají. Hodnota = median a
   p90 (nejbližší pořadí) v hodinách plus počet, kteří nedosáhli.
7. **Frontend.** Stránka `/admin` jen v `editions/cloud.jsx`, anglicky (interní
   nástroj, bez překladů). Odkaz je jen položka v menu účtu, viditelná jen když
   `user.is_admin` z `/api/auth/me`. Stránka sama při 404 ukáže běžnou stránku
   „nenalezeno“.

## Odložené (potřebuje migraci nebo nová oprávnění; v této vlně je smí dělat jen agent pro alembic)

- Součty napříč nájemci jedním SQL dotazem (např. počet transakcí, objem dat,
  rozložení brokerů, retence) vyžadují buď roli s `BYPASSRLS`, nebo
  `SECURITY DEFINER` funkci vracející jen agregáty, nebo agregační tabulku
  plněnou jobem. Nic z toho nestavíme. Dnešní implementace prochází
  pracovní prostory po jednom (cena úměrná počtu prostorů; pevný strop
  `MAX_WORKSPACES`, nad ním se výsledek označí `truncated`).
- Poslední aktivita je z `auth_sessions.last_seen_at` (throttlované); přesnější
  „poslední použití funkce“ by potřebovalo nový sloupec.
- Časová řada (vývoj po dnech) a export CSV: nejsou v rozsahu (jen čtení a bez
  persistence).
- Stav providerů (`provider_health`) je z paměti jedné instance Cloud Run; sdílený
  stav by potřeboval tabulku.

## Testy (psát první)

`backend/tests/test_admin_panel.py` (rychlá sada, SQLite):

- nepovolený uživatel a nepřihlášený → 404 (stejné tělo jako neznámá cesta), žádný audit řádek;
- prázdná/nenastavená proměnná → nikdo; neplatné položky ignorovány;
- povolený → 200 a řádek `admin.view.<stránka>` bez dat v metadatech;
- lokální edice → cesty `/api/admin/*` v aplikaci nejsou; cloud → jsou;
- POST/PUT/PATCH/DELETE → 405;
- odpověď neobsahuje plný e-mail, IP ani token;
- metriky: rozložení tarifů, trial, čas do první hodnoty (median/p90/nikdy), stránkování;
- `is_admin` v `/api/auth/me` jen pro povoleného.

Dále: `tests/test_edition.py` (povrch operátora), `tests/test_auth_coverage.py`
(záznamy v allow-listu: router si kontext řeší sám, aby i nepřihlášený dostal 404),
a řádek v `docs/security/tenant-isolation-matrix.md`. PostgreSQL sada (Alice/Bob
a RLS) tuto vlnu neběží (testovací kontejner patří jinému agentovi), proto je
položka v CHECK.md hlavní relace.

## Ověření

Backend: `python -m pytest tests/ --ignore=tests/postgres -q`. Frontend: `npm test`,
`npm run test:cloud`, `npm run build`, `npm run build:cloud`.
