import "./VideoLink.css";

/* Click-to-load facade for a YouTube video inside a content page (growth plan
   G3). It is only a card with a plain link: no iframe, no third-party script,
   and no request to YouTube or ytimg while the page renders, so the CSP needs
   no change and no third-party cookie is set before the reader clicks. Do not
   hotlink i.ytimg.com thumbnails: pass `thumbnail`, a path under the site's own
   assets, or the token-styled placeholder is drawn instead. Nothing here reads
   window or localStorage, so it renders the same on the server (prerender) and
   in the browser.

   Props
   - videoId       11-character YouTube id. An invalid id renders nothing.
   - title         video title, shown on the card and in the link's name.
   - durationLabel optional, e.g. "3 min".
   - thumbnail     optional local image path (own assets only).
   - utmCampaign   the video's slug (lowercase). Kept on the card as
                   data-video-slug; see the UTM note below.
   - labels        optional strings, English defaults: { watch: "Watch on
                   YouTube", newTab: "opens in a new tab" }. A page passes
                   its own language here (the i18n files are not touched by this
                   component).

   UTM: the YouTube link is the plain watch URL, because UTM values belong on
   the links we put in a video's description (and nowhere on YouTube's own
   URL). For those, use videoDescriptionLink(path, slug), which adds
   utm_source=youtube&utm_medium=video&utm_campaign=<slug> to our own pages
   only (docs/superpowers/plans/2026-11-28-portfyl-growth-channels.md, section 5). */

export const DEFAULT_LABELS = { watch: "Watch on YouTube", newTab: "opens in a new tab" };

const VIDEO_ID = /^[A-Za-z0-9_-]{11}$/;
const SLUG = /^[a-z0-9][a-z0-9-]*$/;
const OWN_HOSTS = new Set(["portfyl.com", "www.portfyl.com"]);

export function youtubeWatchUrl(videoId) {
  return `https://www.youtube.com/watch?v=${encodeURIComponent(videoId)}`;
}

/* The link to put in a video's description. UTM is added only when the target
   is our own page (a path on portfyl.com or an absolute portfyl.com URL);
   any other address is returned unchanged. */
export function videoDescriptionLink(target, slug) {
  if (typeof target !== "string" || !SLUG.test(slug || "")) return target;
  let url;
  try {
    url = new URL(target, "https://portfyl.com");
  } catch {
    return target;
  }
  if (!OWN_HOSTS.has(url.hostname) || url.protocol !== "https:") return target;
  url.searchParams.set("utm_source", "youtube");
  url.searchParams.set("utm_medium", "video");
  url.searchParams.set("utm_campaign", slug);
  return url.toString();
}

function PlayIcon() {
  return (
    <svg className="video-link-play" viewBox="0 0 48 48" width="44" height="44" aria-hidden="true" focusable="false">
      <circle cx="24" cy="24" r="24" fill="currentColor" />
      <path d="M19 15.5v17l14-8.5z" className="video-link-play-glyph" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  );
}

export default function VideoLink({ videoId, title, durationLabel, thumbnail, utmCampaign, labels }) {
  if (!VIDEO_ID.test(videoId || "") || !title) return null;
  const text = { ...DEFAULT_LABELS, ...labels };
  return (
    <p className="video-link" data-video-slug={utmCampaign || undefined}>
      <a className="video-link-anchor" href={youtubeWatchUrl(videoId)} target="_blank" rel="noopener noreferrer">
        <span className="video-link-frame">
          {thumbnail ? <img className="video-link-thumb" src={thumbnail} alt="" loading="lazy" decoding="async" /> : null}
          <PlayIcon />
        </span>
        <span className="video-link-text">
          <span className="video-link-title">{title}</span>{" "}
          <span className="video-link-meta">
            {text.watch}
            {durationLabel ? ` · ${durationLabel}` : ""}
            {" "}
            <span className="video-link-sr">({text.newTab})</span>
          </span>
        </span>
      </a>
    </p>
  );
}
