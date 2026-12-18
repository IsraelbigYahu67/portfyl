---
plan_format: 1
title: "Výkonnost portfolia: pilulky období a tooltip se ziskem, MWRR a TWRR"
status: done
created: 2026-12-18
approved: 2026-12-18
updated: 2026-12-18
branch: feat/performance-mwrr-tooltip
phases:
  - name: "A: server – MWRR za období v /performance"
    status: done
  - name: "B: tooltip grafu a překlady"
    status: done
  - name: "C: pilulky období a režimu grafu"
    status: done
  - name: "D: spojení, testy, buildy, ověření v prohlížeči"
    status: done
---

# Výkonnost portfolia: pilulky období a tooltip se ziskem, MWRR a TWRR

## Záměr

Vlastník chce v kartě „Výkonnost portfolia“ na Dashboardu:

1. **Výběr období (7D, MTD, 1M, 3M, YTD, 1Y, All) jako pilulky.** Dnes jsou to
   samostatná textová tlačítka. DESIGN.md říká, že výběr období sedí v šedé
   drážce s vystouplou aktivní pilulkou, tedy `components/ui/SegmentedControl.jsx`.
   Stejně se převede i přepínač „Hodnota / Růst %“ (dnes ručně psaný).
2. **Tooltip grafu se třemi údaji za vybrané období:**
   - zisk/ztráta v měně (dnes `pnl`),
   - **MWRR %** (peněžně vážený výnos = IRR toků, *za období, ne ročně*),
   - **TWRR %** (časově vážený výnos, dnes `pnl_pct`).

Proč: TWRR ukazuje, jak si vedly investice, MWRR ukazuje, co reálně zažil
investor včetně načasování vkladů (článek Trading 212 o MWRR vs TWRR).
Rozhodnutí vlastníka (2026-12-18): MWRR **za období**, ne anualizovaně, aby šlo
přímo porovnat s TWRR vedle a nevycházely nesmysly u 7D.

## Cíle a ne-cíle

- Tooltip má právě 3 řádky (zisk v měně, MWRR, TWRR) v obou režimech grafu.
  Datum nahoře a řádky benchmarků zůstávají. Hodnota, Vloženo, Celkový zisk a
  Celkové % z tooltipu mizí (pole v API zůstávají, používá je zbytek aplikace).
- Čára v režimu „Růst %“ zůstává TWRR (jen ta se dá férově srovnat s indexy).
- Ne-cíl: měnit XIRR na stránce Analytika, metodiku TWR, nebo přidávat MWRR
  čáru do grafu.
- Anti-cíl: MWRR, které u krátkého období vyjde absurdně (anualizace), nebo
  endpoint, který se kvůli výpočtu citelně zpomalí.

## Návrh výpočtu MWRR za období (server)

V `backend/routers/portfolio.py` `get_performance` → `metrics_from(start)` se
pro každý řádek (konec okna `d`) přidá `pnl_mwrr` (procenta, 2 desetinná místa,
nebo `null`).

- Toky: počáteční hodnota `V0 = values.iloc[0]` v čase 0, externí toky
  `C_i` (vklad +, výběr −; tok v den startu je už ve `V0`, stejně jako dnes v
  `cumulative_external`, i > 0), konečná hodnota `V_d`.
- Čas je zlomek okna: `τ_i = (t_i − start) / (d − start)` ∈ (0, 1].
- Hledá se výnos za období `R` (ne roční sazba), který splní
  `V0·(1+R) + Σ C_i·(1+R)^(1−τ_i) = V_d`. To je IRR přepočtené na délku okna,
  takže odpovídá XIRR z článku, jen neanualizované, a je numericky stabilní i u 7D.
- Start: odhad Modified Dietz `R0 = pnl / (V0 + Σ C_i·(1−τ_i))`. Ten jde spočítat
  pro všechny řádky kumulativními součty (O(n)). Pak několik Newtonových kroků
  (vektorizovaně přes numpy nebo s teplým startem z předchozího řádku). Když
  Newton nekonverguje nebo `1+R ≤ 0`, vrátí se Modified Dietz odhad. Když je
  jmenovatel ≤ 0 (žádný kapitál), vrátí se `null`.
- První řádek okna: `pnl_mwrr = 0.0` (stejně jako `pnl_pct`).
- Bez toků v okně musí `pnl_mwrr` == prostý výnos `V_d/V0 − 1` == TWRR.
- Platí i pro kombinovaný pohled (více portfolií): `V` a `C` jsou už sečtené.
- Výkon: endpoint nesmí zpomalit o víc než desítky ms pro ~2 000 denních bodů.

## Fáze (paralelně, disjunktní soubory)

### A: server (subagent Sonnet)
Soubory: `backend/routers/portfolio.py` (jen `get_performance` + nový pomocník
vedle něj), nový test `backend/tests/test_performance_mwrr.py`.
Testy: bez toků MWRR == TWRR; vklad před růstem → MWRR > TWRR; vklad před
poklesem → MWRR < TWRR; jeden ručně spočítaný případ; prázdný kapitál → `null`;
poslední bod sedí s numerickým řešením rovnice výše.
Spustit `python -m pytest tests/ --ignore=tests/postgres -q` (rychlá sada).

### B: tooltip a překlady (subagent Sonnet)
Soubory: `frontend/src/components/PerformanceChart.jsx`,
`frontend/src/i18n/messages/*.js` (všech 8 jazyků; vlastní i18n i pro fázi C),
nový test `frontend/src/components/PerformanceChart.tooltip.test.jsx`.
Řádky: `t("P&L")` (měna, barva zisk/ztráta), `t("MWRR")`, `t("TWRR")`,
poznámka pod čarou vysvětlí obě zkratky jednou větou. `pnl_mwrr == null` → „—“.
Klíče pro fázi C přidá B: `"Chart mode"`, `"Performance period"`.

### C: pilulky (subagent Sonnet)
Soubor: `frontend/src/pages/Dashboard.jsx` (+ případně jeho testy).
Nahradit ručně psaný přepínač „Hodnota / Růst %“ a řadu období komponentou
`SegmentedControl` (`aria-label={t("Chart mode")}` a `t("Performance period")`).
Na telefonu řada scrolluje, nezalamuje se (to už komponenta umí).
Spustit `npm test -- Dashboard`.

### D: spojení a ověření (hlavní session)
`npm test`, `npm run test:cloud`, `npm run build`, `npm run build:cloud`,
rychlá backend sada, `python scripts/build_obsidian_architecture.py`, kontrola
v prohlížeči (najetí na graf, obě režimy, 7D i All), commit na větev.

## Co zbývá na builderovi
Přesný text poznámky v tooltipu a překlady (věcně, krátce).

## Related
- [[Portfyl]]

## Výsledek (2026-12-18)

- Hotovo na větvi `feat/performance-mwrr-tooltip`: `/performance` vrací
  `pnl_mwrr` (`_period_mwrr_series`, ~25 ms pro 2 000 bodů), tooltip ukazuje
  Zisk/ztráta, MWRR, TWRR, výběr období a režimu jsou `SegmentedControl`.
- Navíc: demo data úvodní stránky (`demo/demoPortfolio.js`) mají stejný význam
  polí jako API (`pnl` od začátku bez vkladů, `pnl_pct` = TWRR, `pnl_mwrr`),
  jinak by tooltip na veřejné stránce ukazoval „MWRR —“.
- Ověřeno: rychlá backend sada, `npm test`, `npm run test:cloud`, oba buildy,
  tooltip v prohlížeči na úvodní stránce (cloud build, oba režimy).
  Dashboard v přihlášené aplikaci se v prohlížeči neověřil (Docker/Postgres
  neběžel); pilulky pokrývá test `Dashboard.async.test.jsx`.
- Doplněno na pokyn vlastníka (2026-12-18): demo na portfyl.com počítalo
  vklady jako zisk (KPI „Výnos portfolia +44,63 %“, režim Růst). Opraveno:
  `showcaseMath.calculateMetrics` je časově vážené (vklad = růst `invested`),
  demo data mají vklad i v hodnotě a výnos +22,91 % (MWRR +22,86 %) proti
  syntetickému S&P 500 +20,31 %. Metodika (cs/en) má odstavec o MWRR v tooltipu.
- Nové pravidlo v CLAUDE.md/AGENTS.md: „Fixing a mechanic: check portfyl.com too“.
- Zbývá: hlavní obrázek úvodní stránky
  `frontend/public/landing/performance-live-20260911.webp` ukazuje staré
  tlačítka období (bez pilulek); nový snímek jde udělat až s běžící aplikací.
