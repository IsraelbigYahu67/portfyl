import { useI18n, msg } from "../i18n/I18nProvider";
import { Badge } from "./ui";
import { ROADMAP, localizedRoadmapItem } from "../lib/roadmap";

const STATUSES = Object.freeze({
  "in-progress": { label: msg("In progress"), tone: "brand" },
  planned: { label: msg("Planned"), tone: "info" },
  done: { label: msg("Done"), tone: "gain" },
});

// The public roadmap, fed by lib/roadmap.js (hand-edited, owner-approved).
// Text goes in as plain React text, never as markup.
export default function RoadmapSection() {
  const { t, language } = useI18n();

  return (
    <section aria-labelledby="roadmap" className="space-y-4">
      <div>
        <h2 id="roadmap" className="text-lg font-bold">{t("Roadmap")}</h2>
        <p className="mt-1 text-sm text-muted">
          {t("What we are working on and what we would like to build next. This is a direction, not a promise: plans change and nothing here has a date.")}
        </p>
      </div>
      <ul className="space-y-6">
        {ROADMAP.map((item) => {
          const { title, body } = localizedRoadmapItem(item, language);
          const status = STATUSES[item.status];
          return (
            <li key={item.title} className="card space-y-2">
              {status && (
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={status.tone} size="sm">{t(status.label)}</Badge>
                </div>
              )}
              <h3 className="text-base font-semibold">{title}</h3>
              <p className="text-sm text-muted">{body}</p>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
