import { Compass } from "lucide-react";
import { useNavigate } from "react-router-dom";
import ErrorScreen from "../components/errors/ErrorScreen";
import { useT } from "../i18n/I18nProvider";
import { HAS_PUBLIC_HOME, TRACKER_HOME } from "../lib/routes";

// The address is not a page of this app (App.jsx decides with isKnownAppPath).
// The server answers the same URL with HTTP 404 (backend/spa_serving.py), so
// this is the screen behind that status. Signed in it sits inside the app shell
// next to the sidebar; signed out it is a full screen with the way back in.
export default function NotFound({ signedIn = false }) {
  const t = useT();
  const navigate = useNavigate();
  const actions = signedIn
    ? [{ label: t("Go to dashboard"), primary: true, onClick: () => navigate(TRACKER_HOME) }]
    : [
        { label: t("Sign in"), primary: true, onClick: () => navigate("/login") },
        // The public home page is not part of the tracker SPA: a full load.
        ...(HAS_PUBLIC_HOME ? [{ label: t("Portfyl home page"), href: "/" }] : []),
      ];
  return (
    <ErrorScreen
      icon={Compass}
      code="404"
      title={t("This page doesn't exist")}
      description={t("The link may be old or mistyped. Nothing in your account has changed.")}
      actions={actions}
      fullScreen={!signedIn}
    />
  );
}
