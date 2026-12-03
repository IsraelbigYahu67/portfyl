// The one layout every Portfyl error screen uses (page not found, a page that
// crashed, a new version, the server out of reach, the portfolio list that
// would not load). Text comes in already translated: this component calls no
// t(), so it also works outside I18nProvider (Root.jsx's boundary).
//
// fullScreen: the screen replaces the whole app (no sidebar), centred on the
// page background. Without it the card sits inside the app shell's content.
//
// actions: [{ label, onClick?, href?, icon?, primary? }]. A primary action is
// the brand pill, the rest are ghost pills (DESIGN.md section 8). An action
// with href renders a plain link, so it also works when JavaScript routing is
// broken (a crashed page, a stale build).
export default function ErrorScreen({
  icon: Icon,
  tone = "brand",
  code,
  title,
  description,
  actions = [],
  fullScreen = false,
  role = "alert",
  children,
}) {
  const chipTone = tone === "loss" ? "text-loss" : "text-brand";
  const card = (
    <div role={role} className="card w-full max-w-md space-y-4 text-center" data-testid="error-screen">
      {Icon && (
        <span className={`card-title-chip mx-auto grid h-12 w-12 place-items-center rounded-full ${chipTone}`}>
          <Icon size={22} aria-hidden="true" />
        </span>
      )}
      {code && <p className="eyebrow tabular-nums">{code}</p>}
      <h1 className="font-display text-xl font-bold text-ink">{title}</h1>
      {description && <p className="text-sm text-muted">{description}</p>}
      {children}
      {actions.length > 0 && (
        <div className="flex flex-col items-stretch justify-center gap-3 pt-1 sm:flex-row sm:items-center">
          {actions.map(({ label, onClick, href, icon: ActionIcon, primary }) => {
            const className = `${primary ? "btn-primary" : "btn-ghost"} min-h-11 inline-flex items-center justify-center gap-2`;
            const content = <>{ActionIcon && <ActionIcon size={16} aria-hidden="true" />}{label}</>;
            return href
              ? <a key={label} href={href} className={className}>{content}</a>
              : <button key={label} type="button" className={className} onClick={onClick}>{content}</button>;
          })}
        </div>
      )}
    </div>
  );
  if (!fullScreen) return <div className="my-8 flex justify-center">{card}</div>;
  return <main className="min-h-screen flex items-center justify-center bg-bg px-4 py-8">{card}</main>;
}
