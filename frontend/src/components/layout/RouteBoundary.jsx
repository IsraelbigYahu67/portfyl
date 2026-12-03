import { Component } from 'react';
import { AlertTriangle, RefreshCw, Sparkles } from 'lucide-react';
import ErrorScreen from '../errors/ErrorScreen';
import { reportError } from '../../errorMonitoring';
import { useT } from '../../i18n/I18nProvider';
import { isStaleBuildError, reloadOnceForNewVersion } from '../../lib/staleBuild';

const reload = () => window.location.reload();

// A class component cannot call hooks, so the fallbacks are their own components.
function CrashScreen({ fullScreen }) {
  const t = useT();
  return <ErrorScreen
    fullScreen={fullScreen}
    tone="loss"
    icon={AlertTriangle}
    title={t("This page could not load")}
    description={t("Your data is safe. Reloading the page usually fixes this.")}
    actions={[
      { label: t("Reload page"), onClick: reload, primary: true, icon: RefreshCw },
      // A plain link: it still works when the router itself is what broke.
      { label: t("Go to home page"), href: "/" },
    ]}
  />;
}

function UpdatedScreen({ fullScreen }) {
  const t = useT();
  return <ErrorScreen
    fullScreen={fullScreen}
    icon={Sparkles}
    title={t("Portfyl has been updated")}
    description={t("A new version of Portfyl is out. Reload the page to load it.")}
    actions={[{ label: t("Reload page"), onClick: reload, primary: true, icon: RefreshCw }]}
  />;
}

// Shown for the moment between catching a stale-build error and the page
// reloading itself.
function UpdatingStatus({ fullScreen }) {
  const t = useT();
  return <div role="status" className={fullScreen ? "min-h-screen flex items-center justify-center text-muted" : "my-8 text-center text-muted"}>
    {t("Updating Portfyl…")}
  </div>;
}

export default class RouteBoundary extends Component {
  // reloading: true while the automatic reload runs, false once it was refused.
  state = { failed: false, stale: false, reloading: false };
  static getDerivedStateFromError(error) {
    const stale = isStaleBuildError(error);
    return { failed: true, stale, reloading: stale };
  }
  componentDidCatch(error, info) {
    if (this.state.stale) {
      if (this.handled) return;
      this.handled = true;
      if (reloadOnceForNewVersion()) return; // expected after a deploy, not a crash: not reported
      this.setState({ reloading: false });
      // The reload did not help (or was already tried): a genuinely broken
      // deploy is worth knowing about, but as a warning, not a crash.
      reportError(error, { level: 'warning', tags: { staleBuild: 'true' }, extra: { componentStack: info?.componentStack } });
      return;
    }
    // A no-op when Sentry isn't configured (no VITE_SENTRY_DSN) -- see errorMonitoring.js.
    reportError(error, { extra: { componentStack: info?.componentStack } });
  }
  render() {
    const { failed, stale, reloading } = this.state;
    const { fullScreen = false } = this.props;
    if (!failed) return this.props.children;
    if (!stale) return <CrashScreen fullScreen={fullScreen} />;
    return reloading ? <UpdatingStatus fullScreen={fullScreen} /> : <UpdatedScreen fullScreen={fullScreen} />;
  }
}
