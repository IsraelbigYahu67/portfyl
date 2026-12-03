import { useEffect, useRef, useState } from "react";
import { CloudOff, Loader2, WifiOff } from "lucide-react";

import { useI18n } from "../../i18n/I18nProvider";
import ErrorScreen from "./ErrorScreen";

// How often the screen quietly checks again on its own.
export const AUTO_RETRY_MS = 30_000;

const browserOnline = () => (typeof navigator === "undefined" ? true : navigator.onLine !== false);

// Shown by AuthProvider instead of the app when the very first account check
// (/auth/me) could not reach the server. It is not a sign-out: the person's
// session is untouched, so retrying (by button, by the browser coming back
// online, or on a timer) simply resumes where they were.
export default function ServerUnavailable({ onRetry, retrying = false }) {
  const { t } = useI18n();
  const [online, setOnline] = useState(browserOnline);
  // The listeners and the timer are set up once; they call the latest onRetry.
  const retryRef = useRef(onRetry);
  retryRef.current = onRetry;

  useEffect(() => {
    const handleOnline = () => {
      setOnline(true);
      retryRef.current?.();
    };
    const handleOffline = () => setOnline(false);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    const timer = window.setInterval(() => retryRef.current?.(), AUTO_RETRY_MS);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
      window.clearInterval(timer);
    };
  }, []);

  return (
    <ErrorScreen
      fullScreen
      icon={online ? CloudOff : WifiOff}
      title={online ? t("We can't reach Portfyl right now") : t("You're offline")}
      description={
        online
          ? t("This is probably a short outage on our side. Your data is safe. Please try again in a moment.")
          : t("Check your internet connection. Portfyl will reconnect on its own once you're back online.")
      }
    >
      <button
        type="button"
        className="btn-primary min-h-11 inline-flex items-center justify-center gap-2"
        onClick={() => onRetry?.()}
        disabled={retrying}
      >
        {retrying && <Loader2 size={16} className="animate-spin" aria-hidden="true" />}
        {retrying ? t("Trying again…") : t("Try again")}
      </button>
    </ErrorScreen>
  );
}
