---
plan_format: 1
title: "Opravy z ověřené právní revize (2026-12-06)"
status: done
created: 2026-12-06
approved: 2026-12-06
updated: 2026-12-06
spec: ../../compliance/2026-12-06-legal-review/overeni/README.md
phases:
  - name: "Vlna 1 – A: billing backend (lhůta D+14 Praha, § 1830a backend, potvrzovací e-mail)"
    status: done
  - name: "Vlna 1 – B: billing frontend (ceník: obnova, podmínky, prodávající; tlačítko odstoupení)"
    status: done
  - name: "Vlna 1 – C: moduly retence (stripe_events, User-Agent v auditu, neověřené účty Firebase)"
    status: done
  - name: "Vlna 1 – D: texty podmínek a zásad (CS + EN)"
    status: done
  - name: "Vlna 1 – E: interní dokumenty (záznamy čl. 30, DPIA screening, test vyváženosti, citace)"
    status: done
  - name: "Vlna 2 – zapojit moduly C do jobs.py, beta_invites při výmazu (po sloučení fix/erasure-*)"
    status: done
  - name: "Vlna 3 – sloučení, testy, buildy, architektura"
    status: done
needs_user:
  - "Doplnit údaje o provozovateli (jméno, IČO, sídlo, rejstřík, kontakt) a s daňovým poradcem rozhodnout o DPH; do té doby zůstávají [[značky]] a build guard blokuje veřejnou registraci."
  - "V dashboardech Google Cloud/Firebase, Neon, Cloudflare, Brevo a Stripe přijmout DPA a uložit PDF; DPA s PostHogem před zapnutím analytiky."
  - "Potvrdit region Neonu a rozhodnout o regionálním log bucketu a replikaci tajemství v Secret Manageru."
  - "Pořídit snímky Stripe Checkout z test režimu (tlačítko, obnova, prodávající, potvrzovací e-mail) a v Dashboardu nastavit odkaz na podmínky."
  - "Rozhodnout: otisky trialu 90, nebo 365 dní; lhůta uchování beta_invites."
  - "Advokát projde upravené texty v docs/legal a otázky z dílčích zpráv revize."
---

# Opravy z ověřené právní revize – implementační plán

**Cíl:** Opravit v kódu a textech to, co ověřená revize
(`docs/compliance/2026-12-06-legal-review/overeni/README.md`, sekce „Co může udělat Claude“)
našla. Nejde o právní poradenství. Texty v `docs/legal` zůstávají koncepty se značkami `[[…]]`,
dokud je neschválí advokát.

Vlna 1 je sloučená v `main` (1b13d9d). Plán `2026-12-06-portfyl-erasure-backups` mezitím sloučil
svou vlnu 2, takže vlna 2 tohoto plánu běží (migrace 0034 s právy pro úklid, zapojení do jobs.py).

## Mimo rozsah (vlastní je jiný plán)

`2026-12-06-portfyl-erasure-backups` řeší smazání zákazníka ve Stripe, záznam o výmazu a obnovu
ze zálohy. Tento plán se proto nedotýká `backend/account_deletion.py`, `backend/jobs.py`,
`backend/routers/account.py`, `backend/stripe_client.py`,
`docs/compliance/data-processing-inventory.md`, `docs/compliance/private-test-retention-policy.md`
ani řádků zásad o zálohách a o Stripe po výmazu.

PostHog: v produkci je vypnutý; mazání profilu a DPA se řeší před jeho zapnutím (needs_user).

## Vlna 1 (paralelně, disjunktní soubory, vlastní worktree pro každého agenta)

| Agent | Soubory |
|---|---|
| A | `backend/billing_config.py`, `backend/routers/billing.py`, `backend/billing_notices.py`, `backend/emails/**`, testy billing |
| B | `frontend/src/pages/Pricing.jsx`, `frontend/src/components/billing/**`, `frontend/src/api.js`, `frontend/src/i18n/messages/*.js`, jejich testy |
| C | nové `backend/retention.py`, `backend/firebase_unverified_cleanup.py`, `backend/auth.py` (zkrácení User-Agent), jejich testy |
| D | `docs/legal/*.md` |
| E | nové `docs/compliance/zaznamy-o-cinnostech-zpracovani.md`, `docs/compliance/dpia-screening.md`, `docs/compliance/trial-fingerprint-balancing-test.md`, `docs/compliance/2026-12-06-legal-review/**` |

Kontrakt A ↔ B: `POST /billing/withdraw` přijímá `{lang, full_name?: str ≤ 200, contact_email?: str ≤ 254}`
a vrací navíc `withdrawal.received_at` (ISO, UTC). `GET /billing/status` vrací
`subscription.withdrawal_ends_at` jako konec dne D+14 v Europe/Prague (v UTC).

## Vlna 2 (po sloučení fix/erasure-*)

Zapojit `retention.py` a `firebase_unverified_cleanup.py` do `account_deletion_cleanup_pass`
v `jobs.py`, doplnit `deploy/cloudrun.md`; `beta_invites` mazat s účtem a po lhůtě, jakmile
vlastník lhůtu rozhodne.

## Vlna 3

Sloučit větve do `main`, spustit backend pytest, `npm test` (local + cloud), oba buildy,
`python scripts/build_obsidian_architecture.py`, aktualizovat stav v revizi.

## Stav (2026-12-06)

Všechny tři vlny jsou v lokálním `main` (68a0f98), nic není pushnuté ani nasazené.
Ověřeno: backend 3309 testů (vlna 1) a 3328 + 542 PostgreSQL testů (vlna 2), frontend
2519 local / 2524 cloud testů, oba buildy. Před nasazením spustit migraci 0034 přes
migrační Job; `PORTFYL_FIREBASE_UNVERIFIED_CLEANUP` začíná na `dry_run`.
