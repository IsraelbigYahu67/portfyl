// Clay switch: a pressed well (off track) with a raised knob. The --clay-*
// shadows only exist under .theme-clay, so each one falls back to the older
// token or a plain shadow and Premium/Classic keep a flat, readable switch.
export default function Toggle({
  checked,
  onChange,
  disabled = false,
  activeClassName = "bg-brand",
  "aria-label": ariaLabel,
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={ariaLabel}
      onClick={() => onChange(!checked)}
      disabled={disabled}
      // shrink-0: in a flex row with a long, wrapping label the switch must keep
      // its 36x20 size, otherwise the pill narrows and the knob sticks out of it.
      className={`group w-9 h-5 shrink-0 rounded-full transition-colors duration-200 relative ${checked ? activeClassName : ""}`}
      style={{
        boxShadow: "var(--clay-inset-sm, var(--shadow-inset, none))",
        ...(checked ? null : { background: "var(--bg-subtle)" }),
      }}
    >
      <span
        // The knob slides with translate (the old `left` change was never animated)
        // on the spring easing from DESIGN.md section 7; pressing squeezes it a little.
        className={`absolute left-0.5 top-0.5 w-4 h-4 rounded-full bg-surface-card-elevated transition-transform duration-300 [transition-timing-function:cubic-bezier(0.34,1.56,0.64,1)] group-active:scale-90 ${checked ? "translate-x-4" : "translate-x-0"}`}
        style={{ boxShadow: "var(--clay-raise-sm, 0 1px 2px rgba(16, 22, 43, 0.25))" }}
      />
    </button>
  );
}
