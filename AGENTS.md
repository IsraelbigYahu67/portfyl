# Portfyl agent instructions

## Pre-launch verification: `CHECK.md`

Everything that has to be checked or done **by hand before launch** (public
cloud sign-up, switching on `PORTFYL_BILLING_ENABLED=1`, a new paid or
legally required feature) goes into **`CHECK.md`** in the repo root, not
into a plan, a hub or the final message only.

- Write it **step by step** for a beginner: each item has **Proč** (why, with
  the law or risk), **Postup** (numbered steps: exact pages, buttons, commands,
  test cards, SQL), **Má vyjít** (the concrete expected result, so a pass or a
  fail is obvious) and **Stav** (left empty; the owner fills in date, who and the
  actual result). Czech, like the existing items.
- Add an item **in the same change** that creates the need for it (code that can
  only be proven in Stripe test mode, an e-mail, a legal text placeholder, a
  test suite that could not run here). Put it in the matching section; never
  delete checked items (they are the evidence).
- When reporting work as done, name the `CHECK.md` items that still have to be
  run, instead of calling the feature verified.

## Fixing a mechanic: check portfyl.com too

When you change or fix a mechanic (a calculation, what a field means, an API
response, a shared component's behavior or look), check whether the public
site **portfyl.com** uses it too, and fix it there **in the same change**.
The public pages reuse app components with their own data and texts, so a fix
made only in the app leaves the website wrong. Grep `frontend/src` for the
component, function and field names, not only the app pages. Places to check:

- **Landing mini demos and their data:** `frontend/src/demo/demoPortfolio.js`,
  `frontend/src/components/showcase/` (`showcaseMath.js`, the panels) and
  `frontend/src/components/landing/minidemo/`. They render the same charts and
  tables as the app (e.g. `PerformanceChart`) from synthetic data, which must
  carry the same fields with the same meaning.
- **Public content pages that explain how it works:** methodology, TWR vs XIRR,
  help articles and calculators in `frontend/src/pages/content/bodies/`,
  `frontend/src/lib/calculators/` and `frontend/src/seo/pages/` (bump the
  page's `lastmod`, in every language version).
- **Screenshots of the app:** `frontend/public/landing/*.webp` and
  `frontend/public/og/`. If the UI they show changed, re-shoot them, or name
  them in your final report as still showing the old UI.

Example (2026-12-18): the performance tooltip got MWRR/TWRR, and the landing
demo, which uses the same chart, had no MWRR and counted deposits as gains.

## Frontend changes: read `DESIGN.md` first

Before making any frontend change (a new or edited page, component, chart,
color, spacing, animation, theme token or CSS), read **`DESIGN.md`** in the
repo root and follow it. It is the source of truth for the live look: the warm
organic palette (including the exact chart series colors and their order),
rounded shapes, Clay depth and shadows, typography floors, hover and motion
rules (`hover-pop-zone`, `pie-pop`, the sliding `SegmentedControl`) and a
checklist. Do not hardcode hex colors or invent new chart colors; use the
tokens it names. If your change alters the look (palette, radii, motion),
update `DESIGN.md` in the same change. `.stitch/DESIGN.md` is a historical
mockup spec and does not override it.

## Architecture map (Obsidian graph): read it, keep it current

`docs/` is an Obsidian vault that maps the whole codebase
(`docs/architecture/README.md`).

- **Finding things:** start at `docs/architecture/hubs/Portfyl.md` (root
  hub), then the area hub, then the generated note for a file:
  `docs/architecture/generated/<backend|frontend|db|ops>/<name>.md`. Each
  note lists imports, importers, frontend callers, endpoints, tables and the
  docs that mention it. To answer "what uses X?", grep `docs/architecture/`
  for `[[X]]`. The code wins if a note disagrees.
- **After changing code:** there is no hook for Codex, so before every commit
  run `python scripts/build_obsidian_architecture.py` (check with `--verify`,
  which exits 1 when stale) and commit the `docs/architecture/generated/`
  changes with your code. Never edit generated notes by hand. On a merge
  conflict inside `generated/`, take either side and rerun the script.
- **Hand-written parts you update yourself:** the hub in
  `docs/architecture/hubs/` when you change how its area works. For a new
  feature area, add a hub and a regex in `HUB_RULES` in the script. A new doc
  ends with a `## Related` section linking at least one hub. `--report` lists
  orphans and broken links.

## Database migration invariant

Every Alembic migration change must keep the application's expected schema
revision in sync. A migration is incomplete until all of the following are true:

1. Add, remove, or rebase the revision under `backend/alembic/versions/`.
2. Set `backend/database.py`'s `EXPECTED_ALEMBIC_HEAD` to the exact current
   revision reported by `alembic heads`. Do this in the same change as the
   migration; never leave the previous revision in application code.
3. Verify that Alembic has exactly one head and that its revision equals
   `EXPECTED_ALEMBIC_HEAD`.
4. Apply `alembic upgrade head` with the migration-owner database credential,
   not the restricted runtime credential, before starting or deploying Portfyl.
5. Start the backend and confirm that `assert_alembic_head()` passes.

Do not commit, deploy, or report a migration task complete while the Alembic
head and `EXPECTED_ALEMBIC_HEAD` differ.

## Parallel session safety

Every plan must be structured so that multiple agent sessions can work in this
repository at the same time without blocking or corrupting each other's work:

1. Each session works on its own dedicated git branch (or git worktree).
   Never commit directly to the shared integration branch; merge/rebase it
   into the shared branch only when the work is finished and verified.
2. Split the plan into independent tasks that touch disjoint sets of files.
   Shared hotspots — `backend/database.py`, `backend/alembic/versions/`,
   config, lockfiles (`package.json`, `requirements.txt`) — must be owned by
   at most one concurrent task. If two tasks must touch the same file, the
   plan must serialize them (assign to different sessions/separate waves)
   instead of running them concurrently.
3. Do not start dev servers, apply migrations, or run other
   resource-mutating commands (DB writes, port-bound processes) while another
   session may depend on the same resources. Prefer isolated instances
   (distinct ports, distinct DB names) or sequence such steps in the plan.
4. After integrating upstream changes, re-run the affected verification
   (tests, `alembic heads` check, lint/typecheck) before reporting a task
   complete. Conflicts introduced by concurrent sessions are resolved locally
   and re-verified, not reported as upstream issues.
