---
plan_format: 1
title: "Portfyl: W2 zbytek, kontrola mapy architektury a měření duplicit v CI"
status: in-progress
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
phases:
  - name: "Položka 79: job architecture-graph (--verify) v ci.yml"
    status: done
  - name: "Položka 77: report duplicit (jscpd) v ci.yml, jen report"
    status: done
needs_user:
  - "Po prvním běhu CI na GitHubu ověřit oba nové joby (CHECK.md položky: job je zelený, při zastaralých generovaných poznámkách červený; artefakt jscpd-report se dá stáhnout)."
---
# Portfyl: W2 zbytek, CI kontrola architektury a měření duplicit

Navazuje na [[2026-12-03-portfyl-vibe-gaps-roadmap]], sekce W2, položky 79 a 77.
Mění se jen `.github/workflows/ci.yml` (a tento plán). Žádný kód aplikace,
žádné `package.json`, `requirements*` ani `*.lock`.

## Fáze 1: položka 79

Nový job `architecture-graph` v `ci.yml`: checkout + Python 3.12 +
`python scripts/build_obsidian_architecture.py --verify`. Skript je jen ze
standardní knihovny (instalace závislostí netřeba) a při zastaralých
generovaných poznámkách končí kódem 1, takže job je blokující. Skript volá
`git ls-files`, proto stačí běžný checkout.

## Fáze 2: položka 77

Nový job `duplicate-code-report` v `ci.yml`: `npx jscpd@4.0.5` (verze
připnutá, nic se neinstaluje do repa) nad `backend` a `frontend/src`, bez
testů, migrací a překladů; `continue-on-error: true`, `--exitCode 0`, takže
nikdy neblokuje. Výstup (konzole + JSON) se nahraje jako artefakt
`jscpd-report`. Žádný práh se zatím nevynucuje; práh se může stanovit, až
bude známa výchozí hodnota (lokálně 0,13 % duplicitních řádků).
