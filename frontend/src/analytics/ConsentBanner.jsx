import { useAnalytics } from "./AnalyticsProvider";
import { CONSENT_STATES } from "./consent";
import { ANALYTICS_COPY, getAnalyticsLanguage } from "./analyticsCopy";

// Anchors are the slugified "8. Cookies ..." headings of the privacy pages.
const PRIVACY_COOKIES_HREF = {
  cs: "/privacy?lang=cs#8-cookies-a-uloziste-v-prohlizeci",
  en: "/privacy?lang=en#8-cookies-and-browser-storage",
};

// Self-gated: renders nothing once consent has been decided, so any parent
// can mount it unconditionally. Accept/Reject are equally prominent,
// keyboard-focusable, and rely on the app-wide :focus-visible outline for a
// visible focus ring.
// `language` is set on the public landing pages, where the URL decides the
// language; elsewhere the saved choice does (getAnalyticsLanguage).
export default function ConsentBanner({ language }) {
  const { consent, acceptAnalytics, rejectAnalytics } = useAnalytics();
  if (consent !== CONSENT_STATES.PENDING) return null;
  const lang = ANALYTICS_COPY[language] ? language : getAnalyticsLanguage();
  const t = ANALYTICS_COPY[lang];

  return (
    <div
      role="region"
      aria-label={t.bannerTitle}
      className="fixed inset-x-0 bottom-0 z-50 border-t border-hairline bg-surface-card-elevated px-4 py-4 shadow-[var(--shadow-ambient)]"
    >
      <div className="mx-auto flex max-w-4xl flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="financial-data text-ink space-y-1">
          <p className="font-semibold">{t.bannerTitle}</p>
          <p>{t.essential}</p>
          <p>
            {t.optional} {t.changeLater}{" "}
            <a href={lang === "cs" ? PRIVACY_COOKIES_HREF.cs : PRIVACY_COOKIES_HREF.en} className="font-medium text-brand-dim underline">
              {t.details}
            </a>
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {/* Same class on both buttons: refusing must look exactly as easy as
              accepting (EDPB Guidelines 03/2022, cookie-banner taskforce 2023). */}
          <button type="button" onClick={rejectAnalytics} className="btn-primary text-sm bg-brand-dim">
            {t.reject}
          </button>
          <button type="button" onClick={acceptAnalytics} className="btn-primary text-sm bg-brand-dim">
            {t.accept}
          </button>
        </div>
      </div>
    </div>
  );
}
