---
plan_format: 1
title: "Portfyl W6: připravenost plateb, backend (zbytek)"
status: done
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
branch: worktree-agent-a5c022fbfcb6df11b
phases:
  - name: "Audit stavu W6 backendu (110, 111, 127, 133, 190)"
    status: done
  - name: "Pole past_due ve stavu plateb + testy (127, 133)"
    status: done
  - name: "Položky pro CHECK.md (127, 128, 130, 133, 190)"
    status: done
needs_user:
  - "Projet ve Stripe test režimu položky 128 (SCA u obnovy), 130 (refund při odstoupení), 133 (paused/refunded) a 127 (dunning e-mail); zapsat výsledek do CHECK.md (položky dodá zpráva agenta, CHECK.md tento plán nemění)."
  - "Advokát projde znění e-mailů withdrawal_confirmed a payment_failed (CS, EN)."
---

# W6 backend: co zbývá

Audit proti HEAD (37aa67b) ukázal, že většina backendu W6 je už hotová
(commity 6c0e231 a ec21233, migrace `0032_billing_notice_state`):

| # | Stav | Kde |
|---|---|---|
| 110 | hotovo | e-mail `withdrawal_confirmed` (`backend/emails/`, 9 jazyků), komentář v `routers/billing.py` i `deploy/cloudrun.md` už mluví o poměrném vrácení, ne o ztrátě práva |
| 111 | hotovo | `POST /api/billing/withdraw` (+ `GET /withdrawal-preview`), audit `billing.withdrawal.requested/completed`, tlačítko na Tarifech |
| 127 | e-mail hotov, pole chybělo | `notify_past_due_if_needed` (jednou za epizodu přes `past_due_notified_at`); přidáno `past_due` do `GET /billing/status` |
| 133 | testy z velké části hotové | `test_billing_w6.py`; doplněno `paused` přes status payload |
| 190 | hotovo | `POST /billing/cancel` s `reason` (enum) a `comment`; důvod jde do Stripe `cancellation_details` a do auditu (jen kód, bez volného textu kvůli PII); migrace netřeba |
| 128, 130 | jen ruční | Stripe test režim, viz zpráva agenta a `deploy/cloudrun.md` |

## Změna

1. `backend/routers/billing.py`: `_status_payload` vrací `past_due` (bool, živé
   předplatné ve stavu `past_due`).
2. `backend/tests/test_billing_past_due_flag.py`: pole `past_due`, stav `paused`.

Migrace: žádná (`EXPECTED_ALEMBIC_HEAD` zůstává `0035_money_numeric_shadow`).
