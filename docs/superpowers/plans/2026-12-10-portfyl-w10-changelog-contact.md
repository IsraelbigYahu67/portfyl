---
plan_format: 1
title: "Portfyl W10: in-app changelog (183) and contact with response time (184)"
status: done
created: 2026-12-10
approved: 2026-12-10
updated: 2026-12-10
phases:
  - name: "1 Tests first (changelog data, support config, nav, pages, dictionaries)"
    status: done
  - name: "2 Implementation: lib/changelog.js, lib/support.js, pages WhatsNew and Help, nav, routes, 8 dictionaries"
    status: done
  - name: "3 Verification: npm test, test:cloud, build, build:cloud, visual check"
    status: done
needs_user:
  - "Confirm the response-time commitment shown in the app: 'within 2 business days' (one constant, SUPPORT_RESPONSE_BUSINESS_DAYS in frontend/src/lib/support.js). It is a promise to customers; change the number or remove the sentence if it cannot be kept."
  - "Approve the wording of the seven seed changelog entries in frontend/src/lib/changelog.js (English and Czech; other languages show the English text) and of the Help & contact page copy."
  - "Confirm support@portfyl.com is the right public support address (taken from the legal pages) and that someone reads it."
---

# W10 share: changelog (183) and Help & contact (184)

Frontend only, no migration, no backend change. Roadmap: `2026-12-03-portfyl-vibe-gaps-roadmap.md`, section W10.

## Design

- **What's new** (`/whats-new`, page `pages/WhatsNew.jsx`): reads one hand-edited file `lib/changelog.js`
  (`{ date, tag, title, body, cs? }`, newest first), grouped by month, month names in the UI language.
  Tags: `new`, `improved`, `security`. A small dot on the sidebar item shows while the newest entry is
  newer than `localStorage["portfyl_changelog_seen"]`; opening the page records it.
- **Help & contact** (`/help`, page `pages/Help.jsx`): support e-mail (`support@portfyl.com`, as in the
  legal pages), the response time from ONE constant in `lib/support.js`, a checklist of what to put in
  a message, a mailto link with a prefilled template (no form), and links to Terms and Privacy.
- Both pages are shared routes (cloud and local), in the System navigation group. Both are listed in
  `routes/appPaths.js` so the server does not answer them with 404.
- i18n: all chrome strings are `t("...")` literals present in all 8 dictionaries (English is the key).
  Changelog entries are long-form content: English text plus an optional Czech block, other
  languages fall back to English (same approach as the legal pages, which exist in Czech and English only).

## Tasks

1. Failing Vitest tests: `lib/changelog.test.js`, `lib/support.test.js`, `pages/WhatsNew.test.jsx`,
   `pages/Help.test.jsx`, extend `navigation.test.js` and `appPaths.test.jsx`.
2. Implement; add dictionary entries for every new string (`i18n/messages.test.js` enforces this).
3. Run `npm test`, `npm run test:cloud`, `npm run build`, `npm run build:cloud`.

## Shared files touched (kept minimal)

`components/layout/navigation.js` (two nav items), `components/layout/DesktopSidebar.jsx` and
`MobileNavDrawer.jsx` (one dot element each), `routes/authenticatedRoutes.jsx` (two route lines),
`routes/appPaths.js` (two paths), `i18n/messages/*.js` (append only).
