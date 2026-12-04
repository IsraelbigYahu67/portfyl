import { fileURLToPath } from "node:url";
import { searchForWorkspaceRoot } from "vite";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import { editionManifestPath, resolveFrontendEdition } from "./edition.config.js";
import { appPathsFor } from "./src/routes/appPaths.js";

// Writes dist/app-routes.json: the paths this build serves (routes/appPaths.js).
// backend/spa_serving.py answers every other path with HTTP 404; without the
// file (dev, an older build) it keeps answering 200.
export function appRoutesPlugin(edition) {
  return {
    name: "portfyl-app-routes",
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "app-routes.json", source: JSON.stringify(appPathsFor(edition)) });
    },
  };
}

export function createConfig({ mode, env = process.env }) {
  const edition = resolveFrontendEdition(env, mode);
  return {
    define: { "import.meta.env.VITE_PORTFYL_EDITION": JSON.stringify(edition) },
    plugins: [react(), appRoutesPlugin(edition)],
    // The cloud prerender (scripts/prerender.mjs) reads the manifest to link
    // a prerendered page's chunk CSS; measure:bundle reads it too.
    build: {
      manifest: edition === "cloud",
      // Never inline a font as a base64 data: URL. Two small Cyrillic Extended
      // subsets of the fontsource faces were inlined, which put about 3.8 KB
      // (gzip) of unused font bytes into the first stylesheet of every page; as
      // files they are fetched only when a page uses their unicode-range.
      // `undefined` keeps Vite's default for everything else.
      assetsInlineLimit: (file) => (file.endsWith(".woff2") ? false : undefined),
    },
    resolve: {
      alias: {
        "@edition-manifest": editionManifestPath(edition),
      },
    },
    server: {
      port: 5173,
      // Lets a quick public tunnel (serveo.net or `cloudflared tunnel --url`)
      // reach the dev server for quick public sharing/testing.
      allowedHosts: [".serveousercontent.com", ".trycloudflare.com"],
      // pages/Legal.jsx imports the legal texts from ../docs/legal, outside
      // the frontend root; the build reads them anyway, dev and Vitest need
      // the folder allow-listed next to the default workspace root.
      fs: { allow: [searchForWorkspaceRoot(process.cwd()), fileURLToPath(new URL("../docs/legal", import.meta.url))] },
      proxy: {
        // Keeps the backend same-origin with the SPA in dev (auth cookies,
        // CSRF header). All backend routes -- including /api/auth/* -- live
        // under /api; there is no separate top-level /login or /logout route.
        "/api": {
          target: env.VITE_API_PROXY_TARGET || "http://localhost:8000",
          changeOrigin: true,
        },
      },
    },
    test: {
      include: ["src/**/*.test.{js,jsx}"],
      globals: true,
      environment: "jsdom",
      setupFiles: "./src/test/setup.js",
      css: false,
      passWithNoTests: true,
    },
  };
}

export default defineConfig(({ mode }) => createConfig({ mode, env: process.env }));
