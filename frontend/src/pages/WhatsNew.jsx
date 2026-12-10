import { useEffect } from "react";
import { useI18n, msg } from "../i18n/I18nProvider";
import { Badge } from "../components/ui";
import RoadmapSection from "../components/RoadmapSection";
import { CHANGELOG, groupByMonth, localizedEntry, markChangelogSeen } from "../lib/changelog";
import { dateLocale, formatLongDate } from "../lib/format";

const TAGS = Object.freeze({
  new: { label: msg("New"), tone: "brand" },
  improved: { label: msg("Improved"), tone: "info" },
  security: { label: msg("Security"), tone: "gain" },
});

function monthTitle(month) {
  const [year, number] = month.split("-").map(Number);
  return new Date(year, number - 1, 1).toLocaleDateString(dateLocale(), { month: "long", year: "numeric" });
}

// In-app changelog, fed by lib/changelog.js, followed by the public roadmap.
// Opening it clears the "new" dot.
export default function WhatsNew() {
  const { t, language } = useI18n();

  useEffect(() => {
    markChangelogSeen(CHANGELOG);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">{t("What's new")}</h1>
        <p className="mt-1 text-sm text-muted">{t("Recent changes to Portfyl, newest first.")}</p>
      </div>

      {groupByMonth(CHANGELOG).map((group) => (
        <section key={group.month} aria-labelledby={`changelog-${group.month}`} className="space-y-4">
          <h2 id={`changelog-${group.month}`} className="data-label">{monthTitle(group.month)}</h2>
          <div className="space-y-6">
            {group.entries.map((entry) => {
              const { title, body } = localizedEntry(entry, language);
              const tag = TAGS[entry.tag];
              return (
                <article key={`${entry.date}-${entry.title}`} className="card space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    {tag && <Badge tone={tag.tone} size="sm">{t(tag.label)}</Badge>}
                    <time dateTime={entry.date} className="financial-meta text-muted">{formatLongDate(entry.date)}</time>
                  </div>
                  <h3 className="text-base font-semibold">{title}</h3>
                  <p className="text-sm text-muted">{body}</p>
                </article>
              );
            })}
          </div>
        </section>
      ))}

      <RoadmapSection />
    </div>
  );
}
