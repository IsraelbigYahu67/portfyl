// Fail-closed guard: a cloud build with public sign-up open
// (VITE_PUBLIC_SIGNUP=true) must not ship the legal texts while they are still
// drafts. Run by `npm run build:cloud` before `vite build`, and on its own with
// `npm run check:legal`.
//
// The public /terms, /privacy and /security pages render the files that
// src/pages/Legal.jsx imports from docs/legal/. A file is a draft while it has
// a pending marker (a `[[...]]` code span, exactly what legalMarkdown.js
// renders as "legal-pending") or draft wording in its header ("DRAFT - DO NOT
// PUBLISH", "NÁVRH – NEZVEŘEJŇOVAT", "(draft)", "(návrh)"). Both definitions
// live in src/lib/legalMarkdown.js (findLegalDraftIssues).
//
// With sign-up not "true" (today's invite-only beta) the script only prints a
// notice and exits 0. The value is read the way Vite reads it for the cloud
// build: the process environment (the Dockerfile's ARG -> ENV) first, then
// frontend/.env* files.
import { existsSync, readFileSync } from 'node:fs';
import { dirname, relative, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { findLegalDraftIssues } from '../src/lib/legalMarkdown.js';

export const SIGNUP_VARIABLE = 'VITE_PUBLIC_SIGNUP';
const CLOUD_MODE = 'edition-cloud';
const MAX_EXCERPT = 90;

const FRONTEND_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const LEGAL_PAGE = resolve(FRONTEND_ROOT, 'src/pages/Legal.jsx');

// The app opens sign-up only for the exact string "true". The guard is a little
// stricter on purpose (surrounding spaces, any case): when in doubt, check.
export function isSignupOpen(env) {
  return String(env?.[SIGNUP_VARIABLE] ?? '').trim().toLowerCase() === 'true';
}

// The legal documents the page bundles, read from its own `?raw` imports so this
// guard can never check a different list than the one that is published.
export function legalDocumentPaths(pageSource, pageFile = LEGAL_PAGE) {
  const paths = [...pageSource.matchAll(/from\s+["']([^"']*docs\/legal\/[^"']+?\.md)\?raw["']/g)]
    .map((match) => resolve(dirname(pageFile), match[1]));
  return [...new Set(paths)];
}

function excerpt(text) {
  const flat = text.replace(/\s+/g, ' ').trim();
  return flat.length > MAX_EXCERPT ? `${flat.slice(0, MAX_EXCERPT - 1)}…` : flat;
}

// Pure decision. `documents` is [{ path, text }] (text null = file missing).
// Returns { ok, skipped, findings: [{ path, line, kind, text }], message }.
export function evaluateLegalReadiness({ env, documents }) {
  if (!isSignupOpen(env)) {
    return {
      ok: true,
      skipped: true,
      findings: [],
      message: `check-legal-ready: ${SIGNUP_VARIABLE} is not "true" (invite-only build); legal texts are not required to be final.`,
    };
  }
  const findings = documents.flatMap(({ path, text }) => (
    text === null || text === undefined
      ? [{ path, line: 0, kind: 'missing', text: 'file not found' }]
      : findLegalDraftIssues(text).map((issue) => ({ path, ...issue }))
  ));
  if (!documents.length) findings.push({ path: LEGAL_PAGE, line: 0, kind: 'missing', text: 'no legal documents found in the page imports' });
  if (!findings.length) {
    return {
      ok: true,
      skipped: false,
      findings,
      message: `check-legal-ready: ${SIGNUP_VARIABLE}=true and all ${documents.length} legal documents are final.`,
    };
  }
  const lines = findings.map(({ path, line, kind, text }) => `  ${path}${line ? `:${line}` : ''}  [${kind}] ${excerpt(text)}`);
  return {
    ok: false,
    skipped: false,
    findings,
    message: [
      `check-legal-ready: refusing to build with ${SIGNUP_VARIABLE}=true while the legal texts are drafts.`,
      `${findings.length} problem(s) in the documents behind /terms, /privacy and /security:`,
      ...lines,
      `Finish the texts (no [[...]] markers, no draft header), or build with ${SIGNUP_VARIABLE} unset to keep sign-up closed.`,
    ].join('\n'),
  };
}

async function effectiveEnv(root) {
  // Vite's own resolution (loadEnv): process.env VITE_* beats frontend/.env.local etc.
  const { loadEnv } = await import('vite');
  return loadEnv(CLOUD_MODE, root, 'VITE_');
}

export async function checkLegalReady({ root = FRONTEND_ROOT, env } = {}) {
  const resolvedEnv = env ?? await effectiveEnv(root);
  const repoRoot = resolve(root, '..');
  const pageFile = resolve(root, 'src/pages/Legal.jsx');
  const paths = isSignupOpen(resolvedEnv) ? legalDocumentPaths(readFileSync(pageFile, 'utf8'), pageFile) : [];
  const documents = paths.map((path) => ({
    path: relative(repoRoot, path).replaceAll('\\', '/'),
    text: existsSync(path) ? readFileSync(path, 'utf8') : null,
  }));
  return evaluateLegalReadiness({ env: resolvedEnv, documents });
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const result = await checkLegalReady();
  (result.ok ? console.log : console.error)(result.message);
  process.exit(result.ok ? 0 : 1);
}
