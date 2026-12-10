import { useSyncExternalStore } from "react";
import { useT } from "../../i18n/I18nProvider";
import { hasUnseenChangelog, subscribeChangelogSeen } from "../../lib/changelog";

// The small "new" dot on the What's new navigation item. Gone once the page
// has been opened since the newest entry (lib/changelog.js).
export default function ChangelogDot() {
  const t = useT();
  const unseen = useSyncExternalStore(subscribeChangelogSeen, () => hasUnseenChangelog(), () => false);
  if (!unseen) return null;
  return (
    <span
      role="img"
      aria-label={t("New")}
      className="ml-auto h-2 w-2 shrink-0 rounded-full bg-brand"
    />
  );
}
