// Build-time prerender of the public pages (cloud edition only; run by
// `npm run build:cloud` after the client build).
//
//   1. SSR-builds src/entry-prerender.jsx into .prerender/ (git-ignored).
//   2. Renders every page in src/seo/publicPages.js (the landing pages plus
//      the content pages registered in src/seo/pages/index.js) to HTML and
//      writes it, with its head metadata and the CSS of the chunks it uses,
//      into dist/prerendered/<path>/index.html. dist/index.html stays the
//      empty app shell: the backend serves it for every non-public path.
//   3. Writes dist/robots.txt and dist/sitemap.xml from the same page list.
//
// The build fails when a page lacks one <h1>, a title, a description or a
// canonical link, renders the loading fallback, or contains an inline script
// (the CSP allows script-src 'self' only; JSON-LD data blocks are not code).
import { mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const PRERENDER_DIR = 'prerendered';

// "/" -> "index.html", "/en/" -> "en/index.html".
export function outputPath(pagePath) {
  if (!pagePath.startsWith('/') || !pagePath.endsWith('/') || pagePath.includes('..')) {
    throw new Error(`Public page paths must be absolute directories ending in "/": ${pagePath}`);
  }
  return `${pagePath.slice(1)}index.html`;
}

// Stylesheets of a lazily loaded page: its own chunk and every chunk it
// statically imports. Linked in <head> so the prerendered HTML is styled at
// first paint instead of waiting for the JS to load the chunk.
export function collectChunkAssets(manifest, entry) {
  const visited = new Set(), css = new Set(), modules = new Set();
  function visit(key) {
    if (visited.has(key)) return;
    const chunk = manifest[key];
    if (!chunk) throw new Error(`Missing manifest entry: ${key}`);
    visited.add(key);
    // Dependencies first, like Vite's own preloading: shared CSS precedes the
    // page's, so the page's rules win ties as they do on a client-side load.
    for (const dependency of chunk.imports || []) visit(dependency);
    if (chunk.file.endsWith('.js')) modules.add(chunk.file);
    for (const file of chunk.css || []) css.add(file);
  }
  visit(entry);
  return { css: [...css], modules: [...modules] };
}

export function validateMarkup(pagePath, markup) {
  const headings = markup.match(/<h1[\s>]/g) || [];
  if (headings.length === 0) throw new Error(`Prerendered ${pagePath} has no <h1>; did it render the fallback?`);
  if (headings.length > 1) throw new Error(`Prerendered ${pagePath} has ${headings.length} <h1> elements; a page has one.`);
  if (/<script/i.test(markup)) throw new Error(`Prerendered ${pagePath} contains an inline <script>, which the CSP blocks.`);
  if (markup.includes('Loading Portfyl')) throw new Error(`Prerendered ${pagePath} rendered the loading fallback.`);
}

// The finished file: the head metadata every public page needs, and no
// script that is code but not a file (src=...). JSON-LD is data and allowed.
export function validateDocument(pagePath, html) {
  if (!/<title>[^<]*\S[^<]*<\/title>/.test(html)) throw new Error(`Prerendered ${pagePath} has no <title>.`);
  if (!/<meta name="description" content="[^"]*[^"\s][^"]*"/.test(html)) throw new Error(`Prerendered ${pagePath} has no meta description.`);
  if (!/<link rel="canonical" href="https:\/\/[^"]+"/.test(html)) throw new Error(`Prerendered ${pagePath} has no canonical link.`);
  if (/<script\b(?![^>]*\bsrc=)(?![^>]*\btype="application\/ld\+json")/i.test(html)) {
    throw new Error(`Prerendered ${pagePath} contains an inline <script>, which the CSP blocks.`);
  }
}

// Union of chunk asset lists; the first occurrence wins, so dependencies
// keep their order.
export function mergeAssets(...sets) {
  return {
    css: [...new Set(sets.flatMap((set) => set.css))],
    modules: [...new Set(sets.flatMap((set) => set.modules))],
  };
}

// The stylesheets and modules a page needs. A landing page uses the Welcome
// chunk; a content page the shared ContentRoute chunk plus its body chunk,
// when `body` names a file under src/pages/content/bodies/.
export function assetsForPage(manifest, page, landingAssets) {
  if (page.kind !== 'content') return landingAssets;
  const route = collectChunkAssets(manifest, CONTENT_CHUNK);
  return typeof page.body === 'string'
    ? mergeAssets(route, collectChunkAssets(manifest, `${CONTENT_BODIES}${page.body}.jsx`))
    : route;
}

// The web fonts the first paint needs, as `assets/<file>.woff2` paths picked
// from the built asset names (their hashes change every build). The Latin
// subset of Inter (text) and Plus Jakarta Sans (headings) serves every page;
// Czech also needs the Latin Extended subset (the diacritics), German does
// not (its umlauts are in the Latin subset). Without the preload the fonts
// are found only after the stylesheet is parsed and swap in late, which
// re-wraps the text (layout shift). JetBrains Mono is left out: it only
// draws small fixed-size numerals.
export function criticalFontFiles(assetNames, language) {
  const subsets = language === 'cs' ? ['latin', 'latin-ext'] : ['latin'];
  const files = [];
  for (const family of ['plus-jakarta-sans', 'inter']) {
    for (const subset of subsets) {
      const pattern = new RegExp(String.raw`^${family}-${subset}-wght-normal-[\w-]+\.woff2$`);
      const match = assetNames.find((name) => pattern.test(name));
      if (match) files.push(`assets/${match}`);
    }
  }
  return files;
}

// The page's own stylesheets and modules go last in <head>, after the
// entry's, so the cascade order matches a client-side load (entry CSS first,
// then the lazy chunk's). Files the template already references are skipped.
export function injectPage(template, { language, head, markup, css, modules, fonts = [] }) {
  const referenced = (file) => template.includes(`/${file}"`);
  // Fonts are fetched in CORS mode, so the preload needs `crossorigin` too or
  // the browser downloads the file twice.
  const assets = [
    ...fonts.map((file) => `<link rel="preload" href="/${file}" as="font" type="font/woff2" crossorigin />`),
    ...css.filter((file) => !referenced(file)).map((file) => `<link rel="stylesheet" href="/${file}" />`),
    ...modules.filter((file) => !referenced(file)).map((file) => `<link rel="modulepreload" href="/${file}" />`),
  ];
  const steps = [
    [/<html lang="[^"]*">/, `<html lang="${language}">`],
    [/<title>[^<]*<\/title>/, head],
    ['</head>', `  ${assets.join('\n    ')}\n  </head>`],
    ['<div id="root"></div>', `<div id="root">${markup}</div>`],
  ];
  return steps.reduce((html, [pattern, replacement]) => {
    if (!(typeof pattern === 'string' ? html.includes(pattern) : pattern.test(html))) {
      throw new Error(`index.html template no longer contains ${pattern}`);
    }
    return html.replace(pattern, () => replacement);
  }, template);
}

const WELCOME_CHUNK = 'src/pages/Welcome.jsx';
const CONTENT_CHUNK = 'src/pages/content/ContentRoute.jsx';
const CONTENT_BODIES = 'src/pages/content/bodies/';

export async function prerender({ root = resolve(dirname(fileURLToPath(import.meta.url)), '..') } = {}) {
  const dist = resolve(root, 'dist');
  const ssrOut = resolve(root, '.prerender');
  const { build } = await import('vite');
  await build({
    root,
    mode: 'edition-cloud',
    logLevel: 'warn',
    build: { ssr: 'src/entry-prerender.jsx', outDir: ssrOut, emptyOutDir: true, manifest: false, copyPublicDir: false },
  });
  try {
    const server = await import(pathToFileURL(resolve(ssrOut, 'entry-prerender.js')).href);
    const template = readFileSync(resolve(dist, 'index.html'), 'utf8');
    const manifest = JSON.parse(readFileSync(resolve(dist, '.vite/manifest.json'), 'utf8'));
    const landingAssets = collectChunkAssets(manifest, WELCOME_CHUNK);
    rmSync(resolve(dist, PRERENDER_DIR), { recursive: true, force: true });
    const assetNames = readdirSync(resolve(dist, 'assets'));
    for (const page of server.PUBLIC_PAGES) {
      const markup = await server.render(page.path);
      validateMarkup(page.path, markup);
      const html = injectPage(template, { language: page.language, head: server.headTags(page), markup, fonts: criticalFontFiles(assetNames, page.language), ...assetsForPage(manifest, page, landingAssets) });
      validateDocument(page.path, html);
      const target = resolve(dist, PRERENDER_DIR, outputPath(page.path));
      mkdirSync(dirname(target), { recursive: true });
      writeFileSync(target, html);
      console.log(`prerendered ${page.path} -> dist/${PRERENDER_DIR}/${outputPath(page.path)}`);
    }
    writeFileSync(resolve(dist, 'robots.txt'), server.robotsTxt());
    writeFileSync(resolve(dist, 'sitemap.xml'), server.sitemapXml());
    console.log('wrote dist/robots.txt and dist/sitemap.xml');
  } finally {
    rmSync(ssrOut, { recursive: true, force: true });
  }
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  prerender().catch((error) => {
    console.error(error);
    process.exit(1);
  });
}
