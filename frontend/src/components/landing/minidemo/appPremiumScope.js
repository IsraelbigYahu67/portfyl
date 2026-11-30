import { CLAY_TOKENS, NEU_TOKENS } from "../../../lib/themeTokens";

// The CSS variables the app sets on <html> for its default Premium look (the
// warm branch of applyAppearance() in App.jsx, tokens NEU_TOKENS), scoped to
// one element so a mini demo on the flat landing page draws with the app's own
// tokens. It carries the glass, blur and chart variables the real components
// read, and no --landing-paper. The mesh gradient the app puts on <body> lives
// on .welcome-minidemo-app instead (Welcome.css), so the translucent cards
// have something to blur over.
//
// One deliberate deviation: --gain and --loss are the darkened Clay variants.
// Premium's own pair (3:1, meant for pills and bars) does not reach 4.5:1 as
// small text on the cream, and the demos print them as text.
export const APP_PREMIUM_SCOPE = Object.freeze({
  "--brand": NEU_TOKENS.brand,
  "--brand-hover": NEU_TOKENS.brandHover,
  "--brand-light": NEU_TOKENS.brandLight,
  "--bg": NEU_TOKENS.bg,
  "--bg-subtle": NEU_TOKENS.bgSubtle,
  "--sidebar-active": NEU_TOKENS.brandLight,
  "--surface-card": NEU_TOKENS.surfaceCard,
  "--surface-card-elevated": NEU_TOKENS.surfaceCardElevated,
  "--border": NEU_TOKENS.border,
  "--hairline": NEU_TOKENS.hairline,
  "--ink": NEU_TOKENS.ink,
  "--muted": NEU_TOKENS.muted,
  "--gain": CLAY_TOKENS.gain,
  "--loss": CLAY_TOKENS.loss,
  "--glass-border-alpha": NEU_TOKENS.glassBorderAlpha,
  "--glass-overlay-alpha": NEU_TOKENS.glassOverlayAlpha,
  "--blur-card": NEU_TOKENS.blurCard,
  "--blur-overlay": NEU_TOKENS.blurOverlay,
  "--shadow-ambient": NEU_TOKENS.shadowAmbient,
  "--shadow-inset": NEU_TOKENS.shadowInset,
  "--radius-card": NEU_TOKENS.radiusCard,
  ...Object.fromEntries(NEU_TOKENS.chart.map((color, i) => [`--chart-${i + 1}`, color])),
});
