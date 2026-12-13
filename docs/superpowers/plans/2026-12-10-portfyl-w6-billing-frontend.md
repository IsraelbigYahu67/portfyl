---
plan_format: 1
title: "W6 platby: frontend (112, 129, 134, 191)"
status: done
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-13
branch: worktree-agent-af8e3b79d05e667ea
phases:
  - name: "Audit: co z 112, 129, 134, 191 už v kódu je (commit 6cfabb9 a další)"
    status: done
  - name: "191: banner čte boolean `past_due` ze stavu billingu (záloha: subscription.status)"
    status: done
  - name: "134: doporučený plán má i vizuální zvýraznění karty (kromě štítku)"
    status: done
  - name: "Testy, build (local + cloud), commit"
    status: done
needs_user:
  - "Rodilý mluvčí zkontroluje překlady 8 jazyků u textů tlačítka objednávky a banneru (nové klíče se nepřidávají, jde o stávající)."
  - "Vizuální kontrola ceníku a banneru při 375 px a na desktopu, past_due ve Stripe test mode (viz CHECK.md položky z hlášení)."
---

# W6 platby: frontend

**Stav 2026-12-13:** hotovo. 191 a 134 jsou v commitu `24f2629` (sloučeno přes
`integ/w2-w6-w9` do `main`, nasazeno). Ruční kontroly zůstávají v `CHECK.md` 8.5 a 8.6.

Audit ukázal, že většina bodů je v kódu od dřívějších commitů:

- 112: text "Order with obligation to pay" je v `pages/Pricing.jsx` i `ConnectStep.jsx`
  a ve všech 8 překladových souborech.
- 129: `DowngradeDialog` + `DowngradePreview` ukazují před downgradem a zrušením,
  co přejde do read-only (stávající `/billing/downgrade-preview`, žádný nový endpoint).
- 134: ceník má štítek "Recommended", seznam limitů a odkaz na podmínky u tlačítka objednávky.
- 191: `PastDueBanner` je v `CloudShell` (jen cloud), zavření platí jen pro session.

Zbývá: `past_due` jako samostatné boolean pole (backend ho doplňuje) a vizuální
zvýraznění doporučeného plánu.
