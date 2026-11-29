// The calculators index page lists whatever the content-page registry holds
// under its path prefix, so a new calculator appears there by being registered
// and nowhere else (growth plan G1: generated, not hand-maintained).

export const CALCULATORS_PREFIX = "/kalkulacky/";

/**
 * @param {Array<{ path: string, language: string, title: string, description: string, noindex?: boolean }>} pages
 * @param {{ prefix?: string, language?: string }} [options]
 * @returns the pages below `prefix` in `language` (the prefix page itself and noindex pages left out),
 *          in registry order
 */
export function pagesUnderPrefix(pages, { prefix = CALCULATORS_PREFIX, language = "cs" } = {}) {
  return pages.filter((page) => page.path.startsWith(prefix) && page.path !== prefix && page.language === language && !page.noindex);
}
