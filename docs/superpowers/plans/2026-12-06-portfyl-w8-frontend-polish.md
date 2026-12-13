---
plan_format: 1
title: "W8 Frontend: vzhled, přístupnost, rychlost"
project: portfyl
status: done
created: 2026-12-06
approved: 2026-12-06
updated: 2026-12-13
branch: wave/w8-frontend
phases:
  - name: "1. Ikony, manifest, theme-color, twitter:image (142, 143)"
    status: done
  - name: "2. Offline stránka přes minimální service worker (146)"
    status: done
  - name: "3. inputMode u čísel a hlídací test (162)"
    status: done
  - name: "4. Datum podle jazyka aplikace (193)"
    status: done
  - name: "5. Textová alternativa ke grafům (166)"
    status: done
  - name: "6. web-vitals do analytiky se souhlasem (168)"
    status: done
  - name: "7. WebP pro obrázky na úvodní stránce (169)"
    status: done
  - name: "8. Kontrola šířky 375 px (161)"
    status: done
  - name: "9. Stránka O nás (139)"
    status: skipped
  - name: "10. Ověření, architektura, report"
    status: done
needs_user:
  - "Ruční kontroly W8 na skutečném zařízení a po nasazení: CHECK.md 13.1 až 13.5 (přihlášená aplikace na 375 px, ikona na ploše a číselná klávesnice, offline stránka, web-vitals v PostHogu se souhlasem i bez něj, čtečka obrazovky u grafů)."
---

# W8 Frontend: vzhled, přístupnost, rychlost

Zdroj: `docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md` (W8) a text
auditu `docs/research/2026-12-03-portfyl-audit-vibe-gaps.md`. Před každou změnou UI
platí `DESIGN.md`: jen tokeny, žádné nové hex barvy v aplikaci. Větev
`wave/w8-frontend`, bez merge do main, bez pushe a nasazení.

Mimo rozsah: 117 (EAA audit potřebuje právníka a skutečný audit, ne kód), stránka
Settings, Login/Register, AuthProvider, export účtu (W7), logika stránek
Dividends/Analytics/Dashboard (combined view).

## Rozhodnutí

- **146 404:** 404 stránka už existuje (`pages/NotFound.jsx`, skutečné HTTP 404 ve
  `spa_serving.py`). Zbývá offline stránka: statická `public/offline.html`
  (dvojjazyčná cs/en, bez skriptů a externích zdrojů, noindex) a `public/sw.js`,
  který zasahuje jen do navigací, zkouší síť a při selhání sítě vrátí offline stránku.
  Nic jiného nekešuje, takže nemůže podržet starý build. Registruje se jen v cloud
  edici v produkčním buildu.
- **193 datum:** jazyk aplikace se předá do `lib/format.js` přes malý modul-level
  setter, který nastaví `I18nProvider`; volající (desítky míst) se nemění.
  Angličtina zůstává `en-US` (beze změny chování), ostatní jazyky dostanou svůj
  locale.
- **168 web-vitals:** knihovna se načte dynamickým `import()` (mimo počáteční
  bundle), metriky jdou jako událost `web_vital` přes existující
  `useAnalytics().capture`, tedy jen po souhlasu s analytikou a přes
  `eventContract` (pevný výčet metrik, zaokrouhlená hodnota, žádná URL).
- **166 grafy:** sdílený popis řady (`lib/chartSummary.js`) a `role="img"` s
  přeloženým popisem u hlavních grafů (výkonnost, cash, alokace, rozpad).
- **169 WebP:** čtyři PNG screenshoty na úvodní stránce na WebP (bezeztrátově),
  OG obrázky zůstávají JPG (sociální sítě), ikony brokerů jsou pod 3 kB, nechávám.
- **139 O nás (přeskočeno):** registr `seo/pages/index.js` přijímá jen text, který člověk
  napsal a zkontroloval, a identita provozovatele je v repu jen v právních konceptech s
  otevřenými poznámkami pro právníka. Bez schváleného textu stránka nevznikne.
- **161 375 px:** v prohlížeči (Playwright, okno 375 px, build cloud) bez vodorovného
  přetečení na veřejných stránkách (landing cs/en/de, /terms, kalkulačky, nápověda,
  404). Přihlášená aplikace potřebuje backend a zůstává k ruční kontrole.

## Ověření

`npm test`, `npm run test:cloud`, `npm run build`, `npm run build:cloud`
(prerender), `python scripts/build_obsidian_architecture.py`.

## Stav 2026-12-13

Úkol 10 hotový: ověření kódu W8 na `main` (commit `e83f7c0`) proběhlo bez nálezů, nic se nemuselo
opravovat. `npm test` (2575 testů), `npm run test:cloud` (2580), `npm run build`, `npm run build:cloud`
a kontrola architektury prošly. Report: `docs/reports/2026-12-13-w8-verification.md` (větev
`worktree-agent-a130fbd3ab9a0fba2`, commit `47fa663`). Plán je hotový; zbývají jen ruční kontroly
člověka v `CHECK.md` 13.1 až 13.5 (proto `needs_user` zůstává). Úkol 9 (O nás) zůstává přeskočený.
