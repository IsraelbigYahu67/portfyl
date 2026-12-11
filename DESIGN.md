# Portfyl design system (source of truth for the live app)

Read this file **before any frontend change** (colors, charts, cards, motion,
typography, new components). It describes what the app looks like *today*.
When you change the look, update this file in the same change.

Not to be confused with `.stitch/DESIGN.md` and
`docs/design/stitch/**/DESIGN.md`: those are Stitch mockup specs (an older
periwinkle clay variant) kept for history. Where they disagree with this file,
this file wins.

## 1. Look and feel

Portfyl is a calm, warm, **organic** finance workspace. Two warm appearances
share one palette and are light-only (they ignore Light/Dark/System):

- **Premium** (`neu`, the default) - frosted, translucent surfaces on a warm
  mesh gradient.
- **Clay** - the same palette with soft, inflated clay depth: raised surfaces
  with an inner highlight, pressed "wells" for inputs/tracks, pill controls,
  24px cards, an edge-attached sidebar. Light always comes from the **top-left**.

Classic (blue / green / purple brand, light and dark) still exists and is
untouched by the organic palette. It keeps its own vivid `GLASS_CHART` series.

Mood: tactile and friendly, but numbers stay crisp and serious. Never neon,
never flat-and-sharp, never glass-blur on Clay.

## 2. Where the tokens live (do not hardcode hex in components)

| What | File |
|---|---|
| Palettes, warm tokens (`NEU_TOKENS`, `CLAY_TOKENS`), chart series, contrast pairs | `frontend/src/lib/themeTokens.js` |
| Applying tokens as CSS variables per theme | `applyAppearance()` in `frontend/src/App.jsx` |
| Chart color/axis/tooltip helpers (`CATEGORICAL`, `NEUTRAL_COLOR`, `GAIN_COLOR`, `LOSS_COLOR`, `TOOLTIP_STYLE`...) | `frontend/src/lib/chartTheme.js` |
| Shape, shadow, hover and clay overrides (`.theme-clay`, `.hover-pop-zone`) | `frontend/src/index.css` |
| Tailwind color/font aliases (`bg-surface-card`, `text-ink`, `text-muted`, `text-brand`, `text-gain`...) | `frontend/tailwind.config.js` |

Use the Tailwind aliases or `var(--token)`; charts take colors from
`CATEGORICAL` / the `--chart-N` variables so they follow the active theme.
Opacity modifiers work on every alias (`bg-loss/10`, `border-brand/30`,
`ring-brand/30`): `tailwind.config.js` wraps each token in a `color-mix`
with an `<alpha-value>` slot. Keep that wrapper for any new color alias, or
Tailwind silently emits no CSS for its `/NN` classes.

## 3. Warm palette (Premium + Clay)

Surfaces and text:

| Token | Value | Use |
|---|---|---|
| `--bg` | `#F3E8DA` | page background (plus the warm mesh gradient) |
| `--bg-subtle` | `#ECE0CF` | pressed wells, tracks, inactive toggle trough |
| `--surface-card` | `rgba(250,245,237,0.78)` Premium / `0.86` Clay | cards |
| `--surface-card-elevated` | `rgba(253,249,243,0.92)` Premium / `0.94` Clay | sidebar, top bar, active pill |
| `--ink` | `#3A352C` | text, figures |
| `--muted` | `#6B6353` | secondary text, axis ticks (AA on the background) |
| `--hairline` / `--border` | `rgba(120,105,84,0.14)` | thin dividers (Clay hides card borders) |
| `--brand` | `#6D7048` | primary buttons, links, focus ring, active nav |
| `--brand-hover` | `#5C5F3C` | hover/pressed brand |
| `--brand-light` | `#E4E5D3` | tinted fills, active nav well, focus halo |
| `--gain` | `#5B7A4C` Premium / `#4A6A3C` Clay | positive P&L |
| `--loss` | `#B8543A` Premium / `#9E4129` Clay | negative P&L |

Gain and loss are never shown by color alone: always add an arrow or a +/-.

### Chart series (the "organic" palette)

Defined once in `NEU_TOKENS.chart` (Clay inherits it) and exposed as
`--chart-1..8` / `CATEGORICAL[0..7]`. Order matters: it is arranged so
neighbouring slices never sit light-on-light or dark-on-dark.

| # | Name | Hex |
|---|---|---|
| 1 | Leafy Green | `#8C8639` |
| 2 | Copper | `#8A4719` |
| 3 | Sunshine | `#B08623` |
| 4 | Ocean | `#3F5F5E` |
| 5 | Espresso | `#282119` |
| 6 | Sand | `#DCC892` |
| 7 | Evergreen | `#2E2C10` |
| 8 | Neutral warm grey (Cash, Other, "no category") | `#8A8478` |

Source swatches the user picked: Cream, Sand, Sunshine, Copper, Leafy Green,
Ocean, Espresso, Evergreen, Deep Sea. The Autumn / Fern / Sky row was
**deliberately excluded**. Cream (`#FFF2D8`) is left out because it vanishes
on cream cards; Deep Sea is left out because it is nearly identical to
Espresso and Evergreen; Sand is a touch deeper than its swatch so it reads on
the cards. Keep new series organic: earthy, saturated enough to read, no neon,
no cool pastel or purple/pink. Slot 8 is always the neutral for Cash/Other.

Classic themes keep `GLASS_CHART` (vivid blue/mint/amber/violet/sky/rose).

## 4. Shape and depth

- Radius: cards **24px** (Clay), nested elevated tiles 14px, inputs 16px,
  `rounded-xl` 20px, `rounded-2xl` 24px, drawer 28px, buttons and
  segmented controls are **pills (999px)**. Clay's desktop sidebar and phone
  top bar are not floating bubbles: they are attached to the screen edge and
  rounded only on the side facing the page (sidebar: right corners 28px, flush
  left/top/bottom; top bar: bottom corners 24px, flush top, a "dynamic island"
  hanging from the top edge). Premium cards use
  `--radius-card` 1.25rem; Classic uses 0.5rem. Prefer rounder over sharper.
- Clay shadows (`.theme-clay` variables): `--clay-raise` (cards),
  `--clay-raise-hover`, `--clay-raise-sm` (small raised: active pill, ghost
  buttons), `--clay-inset-sm` (pressed wells, inputs, tracks),
  `--clay-raise-brand` (primary button). A raised shadow has a warm dark
  bottom-right half and a bright top-left half; insets invert it.
- Clay cards have no visible border; separation comes from depth.
- A `<button>`/`<a>` that borrows the card classes (`bg-surface-card border`:
  benchmark chips, ticker pills) is a pill with `--clay-raise-sm`, never the
  card shadow; an `<input>` with them is an inset well. A row that scrolls
  sideways (`overflow-x-auto`) clips shadows, so give it `p-3` with matching
  negative margins. The desktop sidebar's sliding thumb carries the pressed
  active look (16px radius) so no corner of it peeks out behind the link.
- Pressed/inset = inputs, progress tracks, inactive toggle troughs, nested
  KPI tiles. Raised = cards, active segment, buttons.

## 5. Typography

- **Plus Jakarta Sans** (`font-display`, applied to h1-h3) for headings, KPI
  figures and eyebrow labels. **Inter** for body and tables. **JetBrains
  Mono** for tickers (600 weight).
- Tabular figures on everything numeric (`tabular-nums` / `.tnum`).
- Never set financial text or chart labels below **12px**. Use the semantic
  classes `.financial-headline`, `.financial-data`, `.financial-meta`,
  `.data-label`, `.chart-label`, `.eyebrow` instead of arbitrary sizes.
  **One owner-approved exception:** the per-month value labels above the bars
  in `DividendBarsCard` are 10px on phones (12px from `sm` up), so all
  twelve months fit without hiding any.
- Eyebrow: 12px, 600-700, uppercase, +0.05em tracking. Now only for small
  labels; **card and section titles do not use it.**
- **Card / section title** (`components/ui/SectionHeader.jsx`, classes
  `.card-title`, `.card-title-bar`, `.card-title-chip` in `index.css`): 16px
  (`text-base`), Plus Jakarta Sans 700, `--ink`, sentence case (no uppercase),
  with a 24x3px `--brand` bar underneath. The icon (15px) sits in a 30px raised
  chip (`--surface-card-elevated`, `--clay-raise-sm`, brand-coloured glyph).
  Uppercase is kept for table column heads only. Plain `h2`/`h3`/`h4` headings
  outside `SectionHeader` use `.section-title` (same type, brand bar drawn as a
  background) — never `uppercase tracking-wider text-muted` on a heading.
- **Phone scale** (below 640px, app content `#main-content` only; the
  landing page, auth screens and dialogs keep the normal scale; from 640px up,
  including desktop, nothing is shrunk). One block in
  `index.css` retunes the plain utilities, so components keep writing the
  normal classes:

  | Class | Desktop | Phone |
  |---|---|---|
  | `text-4xl` / `text-3xl` (KPI figures) | 36 / 30px | 26 / 22px |
  | `text-2xl` / `text-xl` / `text-lg` | 24 / 20 / 18px | 19 / 17 / 16px |
  | `text-sm`, `.financial-data` | 14px | 13px (form controls stay 14px) |
  | `text-xs`, labels, chart ticks | 12px | 12px (the floor) |
  | Portfolio hero figure | up to 52px | 26px |
  | `.card` padding | 20-24px | 14px (cards with `p-0`..`p-3` keep theirs) |
  | Page padding | 24px | 12px |
  | `space-y-6`/`gap-6` · `space-y-4`/`gap-4` | 24 · 16px | 12 · 10px |

## 6. Charts

- Colors: only `CATEGORICAL`, `NEUTRAL_COLOR`, `GAIN_COLOR`, `LOSS_COLOR`,
  `SERIES_STYLES` from `chartTheme.js` (CSS vars), never raw hex.
- **Round everything.** Donuts: `paddingAngle={3}` and `cornerRadius` 7-9.
  Bars: `radius={[7, 7, 0, 0]}`; custom div bars use `rounded-t-xl
  rounded-b-lg` or rounder. Lines/areas: `strokeLinecap="round"
  strokeLinejoin="round"`, soft `monotone` smoothing, 2-3px strokes.
  Donut slices have no outline stroke (`stroke="none"`). Recharts drops
  rounding on slices too thin for `cornerRadius`, so feed donut data through
  `withSliceCorners` (`lib/pieCorners.js`) to keep small slices rounded.
- Grid lines barely visible (`GRID_STROKE`), axis ticks use
  `AXIS_TICK_STYLE` (12px, `--muted`), tooltips use `TOOLTIP_STYLE` or the
  `bg-surface-card-elevated` rounded tooltip pattern in `BreakdownChart`.
- Area fills are a faint gradient of the series color.
- Cash and "Other" always use `NEUTRAL_COLOR`.
- A donut slice scales 1.04 on hover (see section 7). To get that on a new
  donut, put the `pie-pop` class on the chart wrapper (inside a
  `.hover-pop-zone` page). The scale origin is the wrapper center; set
  `--pie-cy` if a legend moves the donut center.
- Every donut has a `<Tooltip>` naming the slice under the pointer, and is
  wrapped in `<PieTouchScrub>` (`hooks/usePieTouchScrub.jsx`) so a finger
  dragged across it shows each slice in turn (Recharts alone only reacts to the
  slice a touch starts on). Spread the render-prop argument onto the `<Tooltip>`:
  it floats the tooltip above the fingertip while the finger is down. A drag that
  starts on a slice does not scroll the page; one that starts elsewhere does.

## 7. Motion

All hover motion is opt-in per page with the `hover-pop-zone` class (used on
Dashboard and Allocation) and uses the standalone `translate`/`scale`
properties (not `transform`) so it composes with `animate-fade-up`.
Add `no-block-pop` next to it to keep donut-slice and button hover but leave
cards and tiles still (Allocation does this: its data/text blocks do not move).

- **Touch / phone: no hover leftovers.** A tap leaves `:hover` applied, so on
  `(max-width: 767px), (hover: none)` a card or tile must keep its resting
  shadow and border (no glow, no lift, no scale). `index.css` enforces this
  with `!important` in the touch block, because the pop rules carry
  `:not(.no-block-pop)` and out-rank plain selectors.
- **Flattened cards stay flat.** Cards inside `.phone-merged` (the phone
  dashboard's one-card-per-widget) have no background, border, shadow or radius.
  Any new hover/focus/active rule that sets `box-shadow`, `border-color` or
  `background` on `.card` MUST also be neutralised for
  `.hover-pop-zone:not(.no-block-pop) .phone-merged .card:hover` in **every**
  theme, not only `.theme-clay`. Otherwise a tapped inner card shows up as a
  square box with a different colour (bug seen 2026-11-13 on "Největší pohyby").
  When adding a `.card` state, test it by tapping a card inside a phone widget.
- Spring easing: `cubic-bezier(0.34, 1.56, 0.64, 1)`, about 0.2-0.32s.
- Cards lift 4px and scale 1.01. **Cards that contain a chart
  (`.recharts-wrapper`) lift but never scale**, because scaling blurs the
  text inside. Small tiles (`.pop-tile`: KPIs, metric cards, hero chips)
  lift 3px and scale 1.04. Buttons lift 1px and scale 1.06 (0.97 on press).
- Donut slices scale 1.04 around the donut center (`.pie-pop`), the same
  small growth as a `.pop-tile`.
- Hand-drawn bar columns (`.bar-pop` on the column, `.bar-pop-bar` on the bar;
  `DividendBarsCard`) lift 3px and the bar grows 1.1x from its base with the
  `.pop-tile` brand glow. Unlike the rules above this works outside
  `.hover-pop-zone` (the Dividends page does not opt in).
- **Segmented control** (`components/ui/SegmentedControl.jsx`): one shared
  pill slides to the clicked option; its leading edge moves faster than the
  trailing edge (about 0.28s vs 0.45s), so it stretches and then settles like
  liquid pouring across. No animation on first render. Keep spring overshoot
  small (`cubic-bezier(0.34, 1.1, 0.64, 1)`) so the pill never pokes out of
  the trough.
- **Switch** (`components/ui/Toggle.jsx`): the knob slides with `translate-x`
  (not `left`, which cannot be transitioned) over 0.3s on the spring easing
  above and squeezes to 0.9 while pressed; the track colour fades over 0.2s.
  A settings row with a switch is a `<label>` around it
  (`EmailNotificationsCard`), so a click on the row's text flips the switch too,
  and the "Saved." line fades up again after every save.
- **Phone bottom bar** (`components/layout/BottomNavBar.jsx`) uses the same
  liquid pill (`--sidebar-active`; Clay: `--brand-light` + inset shadow via
  `.bottomnav-pill`). Adding or removing a page grows / collapses its slot
  (`flex-grow` + opacity + scale, about 0.38s) while the neighbours flow over and
  the pill follows frame by frame; a removed page stays mounted (inert) until
  it has collapsed. The user picks the pages (2-5, default four) in Settings >
  Preferences > Phone navigation bar, which shows the same bar as a live preview.
  That setting is hidden from `lg` up, like the bar itself. Stored per device in
  `sb_bottom_nav_items`; "More" is always last and lists every page not in the
  bar.
- **Phone dashboard sections** (`PhoneWidget` / `Collapse` in
  `components/DashboardGrid.jsx`) expand and collapse over 420ms with
  `cubic-bezier(0.22, 1, 0.36, 1)`: the row height eases between `0fr` and `1fr`
  (no measured heights), the content fades and slides down 10px, and the chevron
  turns with a small spring. Content stays mounted until the close has finished
  and overflow is clipped only while moving, so card shadows are not cut off when
  open. A section that is already open on load does not animate.
- **Stock > Valuation History** (`components/stock/ValuationHistoryCharts.jsx`, `.vh-*` in `index.css`): five sparkline tiles in a strip. The page opens with the P/E chart already showing (the first multiple with data if P/E has none; no opening animation on load), and the choice survives a 1Y/5Y/10Y/Max switch. The small tiles show no hover values; values can only be inspected on the opened chart. Clicking one opens its chart in a panel above the strip, only as wide as the content column (never full screen). The opened tile collapses out of the strip (flex-grow, padding, opacity, scale, about 0.38s) while the others flow wider, like the phone bottom bar; the panel height eases between `0fr` and `1fr` (0.42s). Opening another tile "pours" its chart over the open one (a `clip-path` circle grows from the clicked tile's x on the panel's bottom edge, 0.6s) and the previous tile slides back into the strip. Closed with the X button or Escape. Below 1280px the strip scrolls sideways instead of squeezing the tiles. Motion is off under `prefers-reduced-motion`.
- **No hover pop on phones / touch.** Below 768px and on `(hover: none)`
  devices the lift and scale are off for cards, tiles, buttons, donut slices and
  bars, because a tap leaves `:hover` applied and the tapped block would grow.
- `prefers-reduced-motion` turns the hover scale/translate off and shortens
  transitions to ~0; any new motion must respect it.

## 8. Layout and components

- 4px base unit; 24-32px between sections, 24px card padding; keep at least
  24px between raised Clay cards so shadows do not collide.
- Primary action = brand pill; secondary = ghost pill (raised); icon buttons
  are circular.
- A selected choice card gets `outline outline-2 outline-offset-4
  outline-brand` plus a brand `Badge` ("Selected", with a check) and
  `aria-pressed`. Never signal selection with a border or ring alone: Clay
  hides card borders and owns the card box-shadow.
- Segmented controls and period selectors sit in an inset trough with a
  raised active pill (brand-colored bold text).
- **Dropdowns**: never a native `<select>` (its OS list cannot be styled). Use
  `components/ui/Select.jsx` (`options=[{value,label,lang?}]`, `onChange(value)`;
  `.select-*` in `index.css`). The trigger is a pressed well with a chevron that
  turns; the list is a portaled raised panel over solid `--bg` (opens upward when
  there is no room) whose options fade up one after another (28ms stagger, spring),
  the chosen one is brand-coloured with a check. Focus stays on the trigger
  (`aria-activedescendant`); it draws **no ring on click or tap**, only a quiet
  border change for keyboard users. Reduced motion turns the animation off.
- **Portfolio switcher menu** (`PortfolioSwitcher.jsx`): every row starts with a
  `BrokerIcon`, the same broker pictures as the onboarding broker picker
  (`assets/brokers/*.png`; sparkles for sample data, a briefcase otherwise). The
  menu unfolds downward from the button (`.pf-menu`, a 0.32s clip-path reveal)
  and its rows fade up one after another (`.pf-row`, 28ms stagger). Rows show the
  name only, on phone and desktop: no transaction count and no "Default" line.
  Reduced motion turns the animation off.
- Delta/gain-loss: tinted capsule or colored text, always with arrow or sign.
- Badges and dialogs: status labels use `components/ui/Badge.jsx`, a pill with
  six tones (`gain`, `loss`, `warn` = `--chart-3`, `info` = `--chart-4` blue,
  `neutral` = `--chart-8`, `brand`) drawn as a 16% `color-mix` tint of the tone token with text in the
  token, 12px semibold; never Tailwind palette classes. Dialogs use
  `components/ui/Modal.jsx`: an overlay plus a `.card` panel with
  `role="dialog"`, `aria-modal`, `aria-labelledby={titleId}`, focus trapped and
  restored to the opener (`useFocusTrap`), closing on Escape or a backdrop
  click, and no transform motion under reduced motion. The panel carries
  `.dialog-panel` (`index.css`): fully opaque, the translucent
  `--surface-card-elevated` laid over the solid `--bg`, so page text never
  shows through. Any hand-built dialog panel must use the same class.
- Billing notices: `PastDueBanner` (beside `TrialBanner`, in `CloudShell`) is a
  `.card` strip with a `loss` `Badge` and a `btn-primary` action; it can be
  hidden for the session only. The pricing page marks the recommended plan with
  an `info` `Badge` and lists plan limits in a `<dl>` on each card. Plan-change
  and cancel confirmations use `Modal` (`components/billing/DowngradeDialog.jsx`).
- Keyboard focus: 3px brand outline with 2px offset (Clay), 2px elsewhere.
- Touch targets at least 44px on mobile; right-align numbers in tables.
- **Phone shell (below `lg`)**: a sticky top bar, flush with the top edge of the
  screen (`.theme-clay .app-topbar`, bottom corners rounded, not a floating pill)
  (`MobileTopBar`: logo, compact
  `PortfolioSwitcher`, compact `AccountMenu` - the only phone log-out besides
  the drawer) and a fixed bottom bar (`MobileBottomNav`: by default Dashboard,
  Positions = Allocation, Transactions, Dividends, then More; the user can
  choose the pages in Preferences). "More" opens the drawer, which lists the
  pages not in the bar and holds the account menu. The drawer slides in from
  the **right** edge (and slides back out when closed, 0.2s, no motion under
  reduced-motion) and its backdrop dims the whole screen (also around the
  floating bottom bar) but sits just under the bar's z-index, so the bar stays
  on top, visible and tappable, while the panel ends above it. Top bar, drawer and bottom bar share one rule in
  `index.css` that lays the translucent `--surface-card-elevated` over the solid
  `--bg` and blurs it, so page text never shows through; Clay floats the bottom
  bar as a raised pill. `AppShell` adds a spacer so content clears the bar.
- **Tables become cards on phones** (`useIsPhone()`, below 768px, renders only
  one layout): Allocation holdings and sold positions (`HoldingCards`, with a
  `CardSortBar`), insider buys and composition. Ticker and value on top, P&L and
  weight below, no sideways scrolling. Charts keep working; do not squeeze a
  10-column table into 390px.
- **Phone Dashboard**: `DashboardGrid` shows Top movers open and every other
  widget as a collapsed row (remembered in `sb_dashboard_phone_open_v1`);
  "Customize" still edits order and visibility.
- **Control rows scroll, they do not wrap** on phones: `SegmentedControl`,
  `UrlTabs` (right-edge fade while more tabs follow), the Dashboard period and
  benchmark chips and the chart legend. Buttons in them are 40px tall.
- Form controls are 16px on phones (iOS zooms the page for anything smaller);
  info icons and other tiny glyphs get a 44px hit area via `before:-inset-4`.
- **Error screens** all use `components/errors/ErrorScreen.jsx`: one centred
  `.card` (max 448px) with the icon in a round raised `card-title-chip`
  (brand glyph, `--loss` for a real failure), an optional `.eyebrow` code
  ("404"), a Plus Jakarta Sans title, a muted sentence that says the data is
  safe, and brand/ghost pill actions (`href` actions are plain links, so they
  work when routing is broken). `fullScreen` centres it on `--bg` without the
  shell; otherwise it sits in the page content. Screens built on it: page not
  found (`pages/NotFound.jsx`), page crashed and "Portfyl has been updated"
  (`RouteBoundary`), server unreachable (`ServerUnavailable`), portfolios not
  loaded (`App.jsx`). The offline banner (`OfflineBanner`) is a slim
  `--chart-3` 16% tint above the content, "Back online" in `--gain` for 3 s.
  The Cloudflare outage page (`public/errors/outage.html`) is standalone, so it
  repeats the warm palette as hex.
- **Account forms** use `components/auth/FormField.jsx`: `FormField` and
  `PasswordField` (an `.input` with a 44px "show password" eye button on the
  right, `aria-pressed`) put the error under the field it belongs to as a
  `text-xs text-loss` `role="alert"` and set `aria-invalid` +
  `aria-describedby` on the input. An error about the whole attempt (wrong
  e-mail/password pair) sits under both fields and marks both invalid.
  A toast can carry one action (`toast.success(msg, { action })`), shown as a
  brand text button, used for "Undo".
- Numbers follow the display currency everywhere (`formatMoney`,
  `formatQuantity`): CZK reads `5 224,05 Kč`, never `5,224.05 Kč`.

## 9. Checklist for a frontend change

1. Read this file. Reuse the tokens and classes above; do not invent colors.
2. New chart? Palette from `chartTheme.js`, rounded shapes, 12px labels,
   `pie-pop` for donuts.
3. New card/tile? Use `.card` / `.pop-tile`; no per-component shadows.
4. Edition-sensitive change? See the edition rules in `CLAUDE.md`.
5. Run `npm test` and `npm run build` in `frontend/`, then look at it in the
   browser (Premium and Clay) instead of judging from the diff.
6. If the look changed (palette, radii, motion), update this file.

## 10. Public landing (portfyl.com)

The cloud edition's public home (`pages/Welcome.jsx` + `Welcome.css`; one
URL per language: `/` Czech, `/en/`, `/de/`, prerendered at build time) is
**flat and fact-first**, a deliberate break from the app's Clay depth. It always
uses the warm Clay palette, whatever appearance a signed-in user picked, but
none of the Clay shapes: no raised cards, no inset troughs, no blobs, no
pills with dots, no two-tone headings, no decorative icons, no `01/02/03`
counters, no arrow icons on links. It renders outside `App.jsx`, so
`applyAppearance()` never runs there: `Welcome.jsx` scopes the `CLAY_TOKENS`
variables onto the `.welcome` root (`CLAY_STYLE` in `lib/clayStyle.js`; the
home adds no `theme-clay` class, because its mini demos draw the Premium
look; the legal and content pages still add it). `Welcome.css` holds no hex
colors (a test enforces it); hairlines and shadows are `color-mix()` of `--muted` / `--ink`.

- **Surface:** the page is `--landing-paper` (`#FAF5ED`, the Clay card tint at
  full opacity; defined once in `clayStyle.js`). Bands (how it works) use `--bg`.
  Dividers are one hairline, `--w-line` (32% `--muted`). Text is `--ink` and
  `--muted`; the only brand color is the one primary button, the focus ring
  (3px `--brand`) and text links.
- **Layout:** one left-aligned 1120px column (`.welcome-container`, 20px side
  gutter). Headings are one plain statement in Plus Jakarta Sans 700; the hero
  is `clamp(2.25rem, 5.2vw, 3.75rem)`, section titles `clamp(1.6rem, 3vw, 2.25rem)`.
  Body is Inter 17px; sizes are in `rem`, nothing below 12px.
- **Section order:** header, hero, brokers (two groups plus the quiet broker
  check), features (rows, each with its mini demo), how it works with data
  facts, pricing, FAQ, closing, footer.
  Each section is a component in `components/landing/`; copy lives only in
  `pages/welcomeCopy.js` (`cs`, `en`, `de`).
- **Header** (`LandingHeader`): sticky 64px, hairline underneath: logo, four
  in-page links (`#funkce #brokeri #cenik #otazky`), CZ EN DE language links
  (`href` per language, `aria-current`), Log in (to the app) and one primary
  pill. Below 860px only logo, primary pill and a `<details>` menu stay. Menu
  and FAQ are native `<details>`, so the prerendered page works without
  JavaScript. The footer (`LandingFooter`) is four plain columns, five in the
  cloud Czech and English footers, which add a "Guides" column of plain links
  to the articles (`copy.footer.guideLinks`; the crawl path to them); both take
  an `anchorBase` so another public page can link back to the sections.
- **The only raised objects are a screenshot or a mini demo frame.** A screenshot
  (`Shot`) has a 16px radius (12px on phones), a hairline border and one soft
  shadow. Pictures come from `landingImages.js` (English UI, one set for all
  languages; a `null` entry renders no figure). A mini demo (`MiniDemoSlot`,
  one per feature, `MINI_DEMO_KINDS`) uses the same frame
  (`.welcome-minidemo`), and inside it draws the app's own components in the
  app's default **Premium** look, not Clay: `APP_PREMIUM_SCOPE`
  (`components/landing/minidemo/appPremiumScope.js`, from `NEU_TOKENS`; a test
  keeps it equal to the warm branch of `applyAppearance()`) on
  `.welcome-minidemo-app`, plus the app's dictionary for the page's language
  (`I18nProvider`, not saved). The app puts Premium's warm mesh gradient on
  `<body>`; here the same gradient (a test keeps it equal to
  `.theme-premium body`) is the background of `.welcome-minidemo-app` itself,
  so the translucent, blurred cards have something to refract, and nothing
  reaches the page around the frame. The one deviation from Premium's tokens:
  `--gain` / `--loss` are the darker Clay text variants, because Premium's pair
  is only 3:1 and the demos print them as small text. The landing root carries
  no `theme-clay` class (it would give the demo cards Clay shapes); the Clay
  token variables on it come from `CLAY_STYLE`. The landing rules for headings, paragraphs,
  links and focus rings do not apply inside it (`Welcome.css` ends those
  selectors in `:where(:not(.welcome-minidemo-app *))`), so the app components
  look as they do in the app. The HTML holds only the frame's label ("Sample
  portfolio / Made-up numbers, not real returns.", always visible, no digit in
  any prerendered text), the feature's screenshot or a short text as the
  placeholder, with no link under the frame (there is no separate demo page
  any more); the live demo is a lazy chunk
  loaded when the frame comes within 200px of the screen, so Recharts and the
  sample data stay out of the page's static graph (`scripts/landing-bundle-guard.mjs`
  checks that, the +5 KiB gzip limits and the five frames per prerendered page).
  A feature with a demo is a row (text left, frame below); without one, a
  feature with a desktop picture is a row and the rest form a three-column text
  strip. `phone...` pictures are small insets in those old rows only.
- **Call to action** follows `VITE_PUBLIC_SIGNUP`: `"true"` gives the primary
  "try 10 days free" pill to `registerUrl(...)` and a secondary text link
  "Try the live examples" to `#funkce`; otherwise "Try the live examples"
  (`copy.examplesCta`, in the header `examplesCtaShort`) is the primary pill in
  the hero, header and closing and scrolls to the features with the mini
  demos, a status line says "closed beta", and no `/register` link exists
  anywhere on the page. Nothing on the page links to `/demo`: the public demo
  is retired (the server answers `/demo` and `/demo/*` with a 301 to `/`, and
  `Root.jsx` does the same for a client-side navigation), so the examples are
  the only way to try the product without an account. Clicking the examples
  button is an in-page jump: no analytics event, no navigation.
- **Pricing** is shown even while billing is off; the numbers come from
  `lib/planPrices.js` (`PLAN_PRICES_CENTS`, `formatPlanPrice`), shared with
  `Pricing.jsx`. Three plans sit in one hairline-bordered strip.
- The in-app plan page (`pages/Pricing.jsx`) marks the recommended plan
  (Investor) with the "Recommended" badge and a thin `outline-brand/60`
  outline; the current plan keeps the thicker full-strength `outline-brand`.
- Motion is minimal: smooth in-page scrolling and a 150ms button color change,
  both off under `prefers-reduced-motion`.

The language offer (one line under the header, only after mount, never a
redirect) is plain text with an underlined link and a 44px dismiss button.

The public legal pages `/terms` and `/privacy` (`pages/Legal.jsx` +
`Legal.css`, cloud only) use the landing's `LandingHeader` and `LandingFooter`
(section links lead back to the landing in the page's language, via
`anchorBase`) around one flat text column: at most 800px wide on
`--landing-paper`, no card, no shadow, hairline `--w-line` borders only. A row
above the title holds the back link, the Terms/Privacy links and the CZ/EN
`SegmentedControl`; the draft banner and one collapsible contents list follow.
Tables get a hairline border and stack into labelled blocks below 760px.

Public content pages (guides, broker pages, explainers; `pages/content/ContentPage.jsx`
+ `ContentPage.css`, cloud only, registered in `src/seo/pages/index.js`) use
the same `LandingHeader` and `LandingFooter` (language links lead to the page's
sibling versions, else to that language's landing) around one flat article
column at most 720px wide on `--landing-paper`: one H1 in Plus Jakarta Sans
(`clamp(1.9rem, 4.2vw, 2.75rem)`), Inter 17px body at line-height 1.75, h2/h3
scaled down from the landing's, links `--brand` and underlined, hairline
`--w-line` table rules. The "not investment advice" note is a flat tinted
block (`--chart-3` at 16%, as the legal draft banner), the call to action a
hairline-topped row like the landing's closing band. No cards, shadows or hex
colors (`ContentPage.test.jsx` checks both the hex rule and the 12px floor).
