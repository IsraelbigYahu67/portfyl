// Who signs the public content (owner decision O5, 2026-12-19): the founder's
// name and role, nothing more: no photo, no address, no social profile. The
// byline in ContentPage and the Article markup in publicPages.js both read this,
// so the visible text and the structured data cannot disagree.
export const AUTHOR = Object.freeze({
  name: "Jakub Zoubek",
  role: Object.freeze({ cs: "zakladatel Portfylu", en: "founder of Portfyl", de: "Gründer von Portfyl" }),
  // There is no German about page, so German links to the English one.
  path: Object.freeze({ cs: "/o-nas/", en: "/en/about/", de: "/en/about/" }),
});
