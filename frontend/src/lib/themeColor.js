// The browser bar (mobile Chrome, installed web app) follows <meta
// name="theme-color">. index.html ships the Premium page background and
// public/theme-init.js swaps it for dark before first paint; this keeps it in
// step with the page background token (--bg) whenever the appearance changes.
export function syncThemeColor(doc = document) {
  const tag = doc.head?.querySelector('meta[name="theme-color"]');
  const background = doc.documentElement.style.getPropertyValue("--bg").trim();
  if (tag && background) tag.setAttribute("content", background);
}
