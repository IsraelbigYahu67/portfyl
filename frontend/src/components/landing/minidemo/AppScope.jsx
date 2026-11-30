import { I18nProvider } from "../../../i18n/I18nProvider";
import { APP_PREMIUM_SCOPE } from "./appPremiumScope";

// The wrapper every live mini demo draws inside: the app's own default Premium
// tokens on one element (so the real components look as they do in the app),
// the warm mesh-gradient background Welcome.css puts on this same element (the
// glass cards blur it, as they blur <body> in the app), and the app's
// dictionary for the page's language (so their inner labels read in Czech or
// German). The language is only applied here, never saved. Landing styles for
// headings, paragraphs and links do not reach in (see Welcome.css).
export default function AppScope({ language, children }) {
  return (
    <div className="welcome-minidemo-app font-sans text-ink bg-surface" style={APP_PREMIUM_SCOPE}>
      <I18nProvider initial={language}>{children}</I18nProvider>
    </div>
  );
}
