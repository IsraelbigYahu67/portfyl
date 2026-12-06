# syntax=docker/dockerfile:1

# ---- Stage 1: build the React frontend ----------------------------------------
FROM node:22-alpine AS frontend
WORKDIR /app/frontend
# Install from the lockfile first for better layer caching.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
# Build the SPA -> /app/frontend/dist. Firebase web config is public client
# config (protected by Firebase's authorized-domains + security rules, not
# secrecy) but Vite still needs it at BUILD time, not runtime -- and
# .dockerignore deliberately excludes .env* from the build context, so these
# come in as build args instead (pass with `docker build --build-arg ...`).
ARG VITE_FIREBASE_API_KEY
ARG VITE_FIREBASE_AUTH_DOMAIN
ARG VITE_FIREBASE_PROJECT_ID
ARG VITE_FIREBASE_APP_ID
# "true" shows "Continue with Google" (docs/superpowers/plans/2026-10-12-portfyl-google-sign-in.md).
# The service also needs the runtime env PORTFYL_FIREBASE_AUTH_DOMAIN so the
# CSP admits Firebase's popup; see deploy/cloudrun.md.
ARG VITE_FIREBASE_GOOGLE_SIGN_IN=false
# Public OAuth web client ID of the Firebase project's Google provider. The
# button stays hidden without it: Google's popup is opened with this ID.
ARG VITE_GOOGLE_OAUTH_CLIENT_ID=
# Public Cloudflare Turnstile site key for the new-account bot check (see
# "Sign-up bot check" in deploy/cloudrun.md). Empty = the challenge dialog says
# the check is unavailable; the service secret PORTFYL_TURNSTILE_SECRET is
# runtime only and never baked in.
ARG VITE_TURNSTILE_SITE_KEY=
ARG VITE_PORTFYL_EDITION=cloud
# "true" opens public sign-up on the landing page. Closed by default. With "true"
# the build also runs scripts/check-legal-ready.mjs (part of `npm run build:cloud`)
# and FAILS while docs/legal/ still holds drafts; see "Go-live order" in deploy/cloudrun.md.
ARG VITE_PUBLIC_SIGNUP=false
# PostHog Cloud EU activation analytics. Both stay EMPTY until the public
# privacy notice covering PostHog is legally reviewed and published (see
# docs/operations/posthog-activation-analytics.md); empty = no-op adapter, so
# nothing is ever sent. The host must be exactly https://eu.i.posthog.com.
ARG VITE_POSTHOG_KEY=
ARG VITE_POSTHOG_HOST=
ENV VITE_POSTHOG_KEY=$VITE_POSTHOG_KEY \
    VITE_POSTHOG_HOST=$VITE_POSTHOG_HOST
ENV VITE_PORTFYL_EDITION=$VITE_PORTFYL_EDITION \
    VITE_PUBLIC_SIGNUP=$VITE_PUBLIC_SIGNUP \
    VITE_FIREBASE_API_KEY=$VITE_FIREBASE_API_KEY \
    VITE_FIREBASE_AUTH_DOMAIN=$VITE_FIREBASE_AUTH_DOMAIN \
    VITE_FIREBASE_PROJECT_ID=$VITE_FIREBASE_PROJECT_ID \
    VITE_FIREBASE_APP_ID=$VITE_FIREBASE_APP_ID \
    VITE_FIREBASE_GOOGLE_SIGN_IN=$VITE_FIREBASE_GOOGLE_SIGN_IN \
    VITE_GOOGLE_OAUTH_CLIENT_ID=$VITE_GOOGLE_OAUTH_CLIENT_ID \
    VITE_TURNSTILE_SITE_KEY=$VITE_TURNSTILE_SITE_KEY
COPY frontend/ ./
# The public /terms and /privacy pages import their text from docs/legal/
# (frontend/src/pages/Legal.jsx), one level above the frontend root.
COPY docs/legal/ /app/docs/legal/
RUN npm run build:cloud

# ---- Stage 2: Python backend + built SPA (runtime) ----------------------------
FROM python:3.14-slim AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORTFYL_EDITION=cloud \
    PORT=8080
WORKDIR /app

# Backend deps first (layer cached unless the lock changes). The hashed lock is
# generated from requirements.txt -- see "Run it" in CLAUDE.md for how to
# refresh it. --require-hashes makes pip refuse anything the lock does not pin.
COPY backend/requirements.lock ./backend/requirements.lock
RUN pip install --no-cache-dir --require-hashes -r backend/requirements.lock

# Backend source. snowball.db / .env / __pycache__ are kept out via .dockerignore,
# so no data or secrets are baked into the image. The cloud edition's database
# is Neon PostgreSQL, reached at runtime via DATABASE_URL -- nothing DB-related
# is baked into the image or mounted as a volume.
COPY backend/ ./backend/

# Drop the built SPA where FastAPI looks for it: backend/main.py serves
# ../frontend/dist (Section 4), i.e. /app/frontend/dist here.
COPY --from=frontend /app/frontend/dist ./frontend/dist

# Run from the backend dir (mirrors local dev; `main:app` is importable here).
WORKDIR /app/backend
EXPOSE 8080

# Production server: no --reload, bind 0.0.0.0 on the PORT Cloud Run provides
# (default 8080). --proxy-headers so the app trusts Cloud Run's TLS termination.
# DATABASE_URL (Neon PostgreSQL) is required at runtime -- see database.py's
# DatabaseSettings.from_env, which fails closed without it. Because Postgres
# (not single-writer SQLite) is the database, this image is safe to run with
# more than one Cloud Run instance/revision at once; see deploy/cloudrun.md.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips '*'"]
