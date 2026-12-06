---
plan_format: 1
title: "W8 Frontend: vzhled, přístupnost, rychlost"
project: portfyl
status: in-progress
created: 2026-12-06
approved: 2026-12-06
updated: 2026-12-06
branch: wave/w8-frontend
phases:
  - name: "1. Ikony, manifest, theme-color, twitter:image (142, 143)"
    status: done
  - name: "2. Offline stránka přes minimální service worker (146)"
    status: done
  - name: "3. inputMode u čísel a hlídací test (162)"
    status: todo
  - name: "4. Datum podle jazyka aplikace (193)"
    status: todo
  - name: "5. Textová alternativa ke grafům (166)"
    status: todo
  - name: "6. web-vitals do analytiky se souhlasem (168)"
    status: todo
  - name: "7. WebP pro obrázky na úvodní stránce (169)"
    status: todo
  - name: "8. Kontrola šířky 375 px (161)"
    status: todo
  - name: "9. Stránka O nás (139)"
    status: todo
  - name: "10. Ověření, architektura, report"
    status: todo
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
- **139 O nás:** jen pokud se vejde do kontraktu `seo/pages/index.js` a použije
  výhradně fakta, která už jsou v repu (bez vymyšlené právní identity).

## Ověření

`npm test`, `npm run test:cloud`, `npm run build`, `npm run build:cloud`
(prerender), `python scripts/build_obsidian_architecture.py`.
