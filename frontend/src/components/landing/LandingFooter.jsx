import { LANGUAGES } from "../../pages/welcomeCopy";
import { HAS_PUBLIC_HOME, LANDING_PATHS } from "../../lib/routes";
import { useAnalytics } from "../../analytics/AnalyticsProvider";
import { ANALYTICS_COPY } from "../../analytics/analyticsCopy";
import Brand from "./Brand";
import { NAV_TARGETS } from "./LandingHeader";
import { rememberLanguage } from "./languagePrefs";

// The help centre exists in Czech only (growth plan G2), so only a copy that
// defines `footer.help` (cs) shows the link. It is a public cloud page: the
// local edition has no public pages, so its footer (Legal) gets no link.
const HELP_CENTRE_PATH = "/napoveda/";

function AnalyticsPreferencesLink({ language }) {
  const { reopenAnalyticsPreferences } = useAnalytics();
  return <button type="button" className="welcome-preview-link" onClick={reopenAnalyticsPreferences}>{ANALYTICS_COPY[language].manage}</button>;
}

// Columns: about, product, guides (cloud, languages with articles), legal,
// contact. `anchorBase` works as in LandingHeader.
//
// The guides column is the crawl path to the public articles: the footer is on
// the landing, every content page and the legal pages, so each guide gets a
// plain link from pages Google already indexes, not only a sitemap entry.
// `copy.footer.guideLinks` lists [path, label] pairs; every path must be a
// registered content page in the same language (LandingFooter.test.jsx).
export default function LandingFooter({ copy, language, anchorBase = "", languagePaths = LANDING_PATHS }) {
  const others = LANGUAGES.filter(({ code }) => code !== language);
  const guideLinks = HAS_PUBLIC_HOME ? copy.footer.guideLinks ?? [] : [];
  return (
    <footer className="welcome-footer">
      <div className={`welcome-container welcome-footer-grid${guideLinks.length ? " welcome-footer-grid--guides" : ""}`}>
        <div className="welcome-footer-about">
          <a className="welcome-logo" href={`${anchorBase}#nahoru`}><Brand /></a>
          <p>{copy.footer.tagline}</p>
          <p><small suppressHydrationWarning>© {new Date().getFullYear()} Portfyl</small></p>
        </div>
        <div>
          <h3>{copy.footer.product}</h3>
          <ul>
            {NAV_TARGETS.slice(0, 3).map((id, index) => <li key={id}><a href={`${anchorBase}#${id}`}>{copy.nav[index]}</a></li>)}
            <li><a href={`${anchorBase}#funkce`}>{copy.footer.examples}</a></li>
            {HAS_PUBLIC_HOME && copy.footer.help && <li><a href={HELP_CENTRE_PATH}>{copy.footer.help}</a></li>}
          </ul>
        </div>
        {guideLinks.length > 0 && (
          <div>
            <h3>{copy.footer.guides}</h3>
            <nav aria-label={copy.footer.guides}>
              <ul>{guideLinks.map(([path, label]) => <li key={path}><a href={path}>{label}</a></li>)}</ul>
            </nav>
          </div>
        )}
        <div>
          <h3>{copy.footer.legal}</h3>
          <nav aria-label={copy.legalNavigation}>
            <ul>{copy.legal.map(([page, label]) => <li key={page}><a href={`/${page}?lang=${copy.legalLanguage}`}>{label}</a></li>)}</ul>
          </nav>
          <ul><li><AnalyticsPreferencesLink language={language} /></li></ul>
        </div>
        <div>
          <h3>{copy.footer.contact}</h3>
          <ul>
            <li><a href="mailto:support@portfyl.com">support@portfyl.com</a></li>
            <li>
              {others.map(({ code, name }, index) => (
                <span key={code}>{index > 0 && " · "}<a href={languagePaths[code]} hrefLang={code} lang={code} onClick={() => rememberLanguage(code)}>{name}</a></span>
              ))}
            </li>
          </ul>
        </div>
      </div>
    </footer>
  );
}
