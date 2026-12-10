---
plan_format: 1
title: "Portfyl W10: zpětná vazba v aplikaci a veřejná roadmapa (položka 185)"
status: done
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
phases:
  - name: "Plán a testy první (backend pytest, frontend Vitest)"
    status: done
  - name: "Backend: POST /api/feedback (tenant, RLS kontext, audit, rate limit)"
    status: done
  - name: "Frontend: formulář zpětné vazby na stránce Nápověda a překlady"
    status: done
  - name: "Frontend: roadmapa na stránce Co je nového"
    status: done
  - name: "Ověření: rychlá backend sada, Vitest, buildy local a cloud"
    status: done
needs_user:
  - "Schválit znění roadmapy (frontend/src/lib/roadmap.js, anglicky a česky): jsou to veřejné sliby produktu, i když bez termínů."
  - "Zkontrolovat a případně doplnit zásady ochrany osobních údajů: text zpětné vazby (až 2000 znaků, kategorie, cesta stránky, uživatel a pracovní prostor) se ukládá po dobu existence pracovního prostoru a maže se s ním; doba uchování zatím není stanovena."
  - "Zpětnou vazbu číst a třídit ručně (SQL proti databázi), dokud admin panel nebude umět tabulku feedback_messages zobrazit."
  - "Před nasazením spustit migrační Job (migrace 0036_w10_notifications_feedback musí být na Neonu) a projít položky v CHECK.md k této funkci."
---
# Portfyl W10: zpětná vazba a roadmapa (185)

Zdroj: roadmapa [[2026-12-03-portfyl-vibe-gaps-roadmap]], položka 185. Schéma
(`feedback_messages`, migrace 0036) dodala vlna [[2026-12-10-portfyl-w10-schema]].
Hub: [[Tenancy and RLS]].

## Rozsah

1. **Zpětná vazba.** `POST /api/feedback`, jen zápis (tenant nic zpět nečte,
   čtení bude mít admin panel jiného agenta). Formulář je sekce na stránce
   Nápověda (`FeedbackForm.jsx`).
2. **Roadmapa.** Ručně psaný datový soubor `frontend/src/lib/roadmap.js`,
   vykreslený jako sekce „Roadmap“ na stránce Co je nového
   (`RoadmapSection.jsx`), s upozorněním, že nejde o závazek.

## Smlouva API

`POST /api/feedback`, přihlášený uživatel, CSRF povinné, pracovní prostor z
kontextu požadavku (stejně jako ostatní tenant routery: `require_csrf` →
`get_request_context` nastaví RLS kontext).

Tělo (striktní Pydantic, `extra=forbid`): `category` (`bug|idea|question|other`),
`message` (1 až 2000 znaků po ořezu okrajových mezer, bez řídicích znaků kromě
nového řádku a tabulátoru), `page_path` (volitelné, nejvýše 200 znaků, musí
začínat `/`, bez řídicích znaků). `workspace_id` a `user_id` se berou jen z
kontextu požadavku, `status` klient nezadává (vždy `new`).

Odpověď `201 {"ok": true, "public_id": "<uuid>"}`; nic jiného. Chyby: 422
(validace), 401 (bez přihlášení), 403 (CSRF), 429 (limit).

Audit: `feedback.created`, `target_type=feedback`, `target_id=public_id`,
metadata jen `{category}`; text zprávy se do auditu nikdy neukládá.

Rate limit: existující infrastruktura `rate_limit.consume_rate_limit`
(pevné okno v `rate_limit_buckets`), pravidlo `feedback` s pevným výchozím
5 za hodinu na uživatele, bez nové povinné proměnné prostředí. Jako ostatní
pravidla běží jen v cloud edici (v local edici chybí klíč limiteru).

Zpráva je nedůvěryhodný prostý text: frontend ji nikdy nevykresluje jako HTML
(formulář ji jen odesílá, zpět se nezobrazuje).

## Mimo rozsah (předá integrátor)

- `backend/workspace_export.py`: export `feedback_messages` (čl. 15 a 20 GDPR) a
  zvýšení `EXPORT_SCHEMA_VERSION`.
- Admin panel pro čtení a změnu `status`.
- Retence zpětné vazby a text zásad ochrany osobních údajů.

## Fáze

1. Testy první: `backend/tests/test_feedback.py`, `frontend/src/components/FeedbackForm.test.jsx`,
   `RoadmapSection.test.jsx`, `lib/roadmap.test.js`.
2. Backend router `backend/routers/feedback.py`, registrace v `main.py`
   (jedna řádka), `tests/test_csrf_coverage` bez změny (router je pod `/api`).
3. Frontend formulář, API funkce `sendFeedback` v `api.js`, `/feedback` mezi
   přístupy bez portfolio_id, překlady do 8 slovníků.
4. Roadmapa: soubor s 5 až 7 položkami, komponenta, zapojení do `WhatsNew.jsx`,
   překlady, česká verze položek v souboru.
5. Ověření: backend `pytest tests/ --ignore=tests/postgres`, `npm test`,
   `npm run test:cloud`, `npm run build`, `npm run build:cloud`. PostgreSQL
   sada (RLS Alice/Bob pro `POST /api/feedback`) se tu nespouští, viz CHECK.md.
