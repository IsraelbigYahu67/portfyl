import { useEffect, useState } from "react";
import { Wifi, WifiOff } from "lucide-react";
import { useT } from "../../i18n/I18nProvider";
import { useOnlineStatus } from "../../hooks/useOnlineStatus";

const BACK_ONLINE_MS = 3000;

// Slim, non-blocking notice at the top of the signed-in app's content. Offline
// it stays until the connection returns, then says "Back online" for a moment.
// Nothing renders while the app has been online the whole time. The live-region
// wrapper is always mounted so screen readers announce the text when it appears.
export default function OfflineBanner() {
  const t = useT();
  const online = useOnlineStatus();
  const [phase, setPhase] = useState(online ? "hidden" : "offline");

  useEffect(() => {
    if (!online) {
      setPhase("offline");
      return undefined;
    }
    let timer;
    setPhase((current) => {
      if (current !== "offline") return current;
      timer = window.setTimeout(() => setPhase("hidden"), BACK_ONLINE_MS);
      return "restored";
    });
    return () => window.clearTimeout(timer);
  }, [online]);

  const offline = phase === "offline";
  const Icon = offline ? WifiOff : Wifi;
  const token = offline ? "var(--chart-3)" : "var(--gain)";

  return (
    <div role="status" aria-live="polite" data-testid="offline-banner-region">
      {phase !== "hidden" && (
        <div className="offline-banner-in px-3 pt-3 sm:px-6 sm:pt-6">
          <div
            data-tone={offline ? "warn" : "gain"}
            className="flex items-center gap-2.5 rounded-[var(--radius-card)] border border-hairline px-4 py-2.5 text-sm font-semibold text-ink"
            style={{ background: `color-mix(in srgb, ${token} 16%, var(--surface-card))` }}
          >
            <Icon size={16} aria-hidden="true" className="shrink-0" style={{ color: token }} />
            <span className="min-w-0">
              {offline
                ? t("You're offline. Portfyl will refresh your data when the connection is back.")
                : t("Back online")}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
