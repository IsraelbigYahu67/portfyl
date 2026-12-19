import json
import logging
import os
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response

from logging_setup import configure_logging, correlation_id_var

configure_logging()

# yfinance logs "possibly delisted" / "no earnings dates found" at ERROR
# level for tickers Yahoo simply lacks data for (newly-listed names like
# AVEX, ETFs missing under their LSE symbol, etc). Our code handles missing
# data gracefully via empty/null checks; suppress the noise.
logging.getLogger("yfinance").setLevel(logging.CRITICAL)

from billing_config import BillingConfig
from database import SessionLocal, assert_alembic_head, get_db
from edition import Edition, edition_from_env, operator_surface_allowed
from entitlements import EntitlementDenied, entitlement_denied_handler
from error_monitoring import configure_sentry
from cloud_gate import CloudApiGateMiddleware
from security_headers import SecurityHeadersMiddleware
import spa_serving
import legal_evidence
import turnstile
from rate_limit import (
    InvalidClientIp,
    RateLimitExceeded,
    RateLimitUnavailable,
    invalid_client_ip_handler,
    rate_limit_exceeded_handler,
    rate_limit_unavailable_handler,
)
from emails import notify as email_notify
from routers import portfolio, market, analytics, broker, portfolios, watchlists, benchmarks, ibkr, etoro, options, polymarket, discord, notes, cash, alerts, settings, allocation_targets, broker_requests, feedback, capabilities, auth as auth_router, auth_email
from tenancy import (
    RequestContextError,
    csrf_guard,
    get_request_context,
    request_context_error_handler,
)

PORTFYL_EDITION = edition_from_env(os.environ)
configure_sentry(environment=PORTFYL_EDITION.value)
# The cloud edition publishes no interactive API docs or schema: /docs,
# /redoc and /openapi.json then fall through to the SPA fallback like any other
# unknown path. The local edition keeps them for the owner.
_api_docs_kwargs = (
    {"docs_url": None, "redoc_url": None, "openapi_url": None}
    if PORTFYL_EDITION is Edition.CLOUD
    else {}
)
app = FastAPI(title="Portfyl API", version="1.0.0", **_api_docs_kwargs)
app.state.portfyl_edition = PORTFYL_EDITION
# Payments exist only in the cloud edition; the local edition never reads the
# Stripe variables. from_env fails closed on an incomplete cloud config.
app.state.billing_config = (
    BillingConfig.from_env(os.environ)
    if PORTFYL_EDITION is Edition.CLOUD
    else BillingConfig(enabled=False, app_url="")
)
# The proof of terms acceptance and withdrawals is keyed with the trial
# fingerprint key; with billing on, a cloud start without it fails closed.
legal_evidence.require_fingerprint_key(
    os.environ, cloud=PORTFYL_EDITION is Edition.CLOUD
)
# Sign-up bot check (Cloudflare Turnstile). Fails closed at import: the cloud
# edition needs PORTFYL_TURNSTILE_SECRET, or an explicit
# PORTFYL_TURNSTILE_DISABLED=1; local is always off.
app.state.turnstile_config = turnstile.TurnstileConfig.from_env(os.environ, PORTFYL_EDITION)
# Portfyl's own verification / password-reset e-mails (Brevo). Built once; never
# raises and makes no network call -- a missing or broken setting leaves it None
# and the frontend falls back to Firebase's e-mail.
app.state.portfyl_mailer = auth_email.build_mailer(os.environ, PORTFYL_EDITION)
# The account notices (password changed, deletion scheduled / done) are sent
# outside the e-mail routes too; share this mailer with them so they use the same
# transport and the same health flag instead of building a second one.
email_notify.set_default_mailer(app.state.portfyl_mailer)
app.add_exception_handler(
    auth_router.AuthAPIError,
    auth_router.auth_api_error_handler,
)
app.add_exception_handler(
    RequestContextError,
    request_context_error_handler,
)
app.add_exception_handler(EntitlementDenied, entitlement_denied_handler)
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_exception_handler(RateLimitUnavailable, rate_limit_unavailable_handler)
app.add_exception_handler(InvalidClientIp, invalid_client_ip_handler)


def _json_safe(value):
    """`value` as strict JSON, or its repr when that is impossible (NaN, Inf, objects)."""
    if isinstance(value, BaseException):
        # pydantic puts the raised ValueError into `ctx`; the encoder would
        # reduce it to {}, losing the message.
        return str(value)
    try:
        encoded = jsonable_encoder(value)
        json.dumps(encoded, allow_nan=False)
        return encoded
    except (TypeError, ValueError):
        return repr(value)


async def request_validation_error_handler(_request: Request, exc: RequestValidationError):
    """Answer 422 even when the rejected input cannot be serialised.

    Starlette parses JSON with `json.loads`, which accepts the literals NaN and
    Infinity. FastAPI's default handler echoes the offending value back as
    `input`; JSONResponse renders with allow_nan=False, so that echo raised and
    the client got a 500 instead of the 422. Unserialisable `input` and `ctx`
    values are replaced by their repr.
    """
    errors = []
    for error in exc.errors():
        safe = dict(error)
        if "input" in safe:
            safe["input"] = _json_safe(safe["input"])
        if "ctx" in safe:
            safe["ctx"] = {key: _json_safe(item) for key, item in safe["ctx"].items()}
        errors.append(safe)
    return JSONResponse(status_code=422, content={"detail": errors})


app.add_exception_handler(RequestValidationError, request_validation_error_handler)


# The desktop SPA is same-origin (baked into the image), but the native app calls
# cross-origin from Capacitor's local origins, so those are allowed here;
# FRONTEND_ORIGIN adds any extras. The Vite dev-server origins are local-only:
# the cloud edition has no dev server, so allowing them there would only let a
# page on a developer's localhost call the production API.
_dev_server_origins = (
    []
    if PORTFYL_EDITION is Edition.CLOUD
    else [
        "http://localhost:5173",   # Vite dev server
        "http://localhost:3000",
    ]
)
_cors_origins = _dev_server_origins + [
    "https://localhost",       # Capacitor Android (androidScheme: "https")
    "capacitor://localhost",   # Capacitor default / iOS scheme
]
_frontend_origin = os.getenv("FRONTEND_ORIGIN")
if _frontend_origin:
    # Optional extra allowed origin(s), comma-separated (e.g. a hosted frontend).
    _cors_origins.extend(o.strip() for o in _frontend_origin.split(",") if o.strip())

if PORTFYL_EDITION is Edition.CLOUD:
    # Registered before CORSMiddleware's own add_middleware() call so it
    # ends up more inner than CORS in Starlette's wrap order (later-added
    # middleware wraps outermost) -- CORS then still decorates this gate's
    # own direct 400/403/429/503 responses instead of skipping them.
    app.add_middleware(CloudApiGateMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # Cross-origin clients (the mobile app) read the list size from this header.
    expose_headers=["X-Total-Count"],
)

# Added after CORS so it wraps outermost and compresses the final response
# body (JSON payloads like a full-history performance series run well past
# minimum_size uncompressed; small responses are left alone).
app.add_middleware(GZipMiddleware, minimum_size=500)

# Added after GZip so it wraps the rendered SPA HTML at the very outermost
# layer and sees the final Content-Type; it only stamps headers onto
# text/html responses, so it never touches JSON API responses or static
# assets served from /assets.
app.add_middleware(SecurityHeadersMiddleware)


@app.middleware("http")
async def _stamp_correlation_id(request: Request, call_next):
    """Every log line emitted while handling this request carries the same
    id (logging_setup.RedactingFormatter's %(correlation_id)s), so a single
    request's log lines can be grepped together without exposing anything
    about the request itself."""
    token = correlation_id_var.set(uuid.uuid4().hex[:12])
    try:
        return await call_next(request)
    finally:
        correlation_id_var.reset(token)


# Every state-changing /api route is CSRF-checked centrally (tenancy.csrf_guard);
# the auth router is the exception because it runs its own checks and
# /auth/session must work without a token. internal_jobs (below) is outside /api.
_CSRF_DEPENDENCIES = [Depends(csrf_guard)]

app.include_router(auth_router.router, prefix="/api")
# Unauthenticated, no session cookie, so no CSRF dependency (like /auth/session);
# rate-limited per IP and per account/address instead.
app.include_router(auth_email.router, prefix="/api")
app.include_router(capabilities.build_router(PORTFYL_EDITION), prefix="/api", dependencies=_CSRF_DEPENDENCIES)
if PORTFYL_EDITION is Edition.CLOUD:
    from routers import billing

    app.include_router(billing.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
    # Stripe authenticates the webhook by signature and sends no session
    # cookie, so it has no request context; csrf_guard lets cookie-less
    # requests through and stays only to keep every mutating route covered.
    app.include_router(billing.webhook_router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
    # Always mounted in cloud; the route answers {"enabled": false} while
    # PORTFYL_REFERRALS_ENABLED is off.
    from routers import referrals as referrals_router

    app.include_router(referrals_router.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
    # One-click unsubscribe from the lifecycle e-mails: public, authorised by
    # the signed token in the link, so no session and no CSRF dependency.
    from routers import email_unsubscribe

    app.include_router(email_unsubscribe.router, prefix="/api")
    if not app.state.billing_config.enabled:
        # No-payment plan switching for the private test. Never mounted once
        # real payments are on (entitlements also ignores it then).
        from routers import test_plans

        app.include_router(test_plans.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
if operator_surface_allowed(PORTFYL_EDITION, "admin_panel"):
    # Read-only operator panel: cloud only, allowlisted identities only, 404 to
    # everyone else (routers/admin.py). It is GET-only, so the CSRF dependency
    # is only here to keep every /api router covered the same way.
    from routers import admin as admin_router

    app.include_router(admin_router.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(portfolios.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(portfolio.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(
    market.router,
    prefix="/api",
    dependencies=[Depends(csrf_guard), Depends(get_request_context)],
)
app.include_router(analytics.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
if PORTFYL_EDITION is Edition.LOCAL:
    # Imported only in the local edition so cloud never registers the owner-only
    # Tax Report operation (and it stays absent from OpenAPI).
    from routers import local_features

    app.include_router(
        local_features.router,
        prefix="/api",
        dependencies=[Depends(csrf_guard), Depends(get_request_context)],
    )
app.include_router(broker.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(
    watchlists.router,
    prefix="/api",
    dependencies=[Depends(csrf_guard), Depends(get_request_context)],
)
app.include_router(benchmarks.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(ibkr.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(etoro.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(
    options.router,
    prefix="/api",
    dependencies=[Depends(csrf_guard), Depends(get_request_context)],
)
app.include_router(polymarket.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(discord.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(notes.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(cash.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(allocation_targets.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(broker_requests.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(feedback.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(alerts.router, prefix="/api", dependencies=_CSRF_DEPENDENCIES)
app.include_router(
    settings.router,
    prefix="/api",
    dependencies=[Depends(csrf_guard), Depends(get_request_context)],
)
if PORTFYL_EDITION is Edition.CLOUD:
    # Cloud Scheduler-triggered job endpoints, replacing the in-process
    # pollers _start_background_pollers only registers in the local
    # edition. Not under /api -- own OIDC auth, no cookie/CSRF session.
    from routers import internal_jobs

    app.include_router(internal_jobs.router)


_JOB_MAX_AGES = {
    "alerts": timedelta(minutes=30),
    "autosync": timedelta(hours=2),
    "dividends": timedelta(hours=25),
    "broker_backfill": timedelta(minutes=30),
}
if PORTFYL_EDITION is Edition.CLOUD:
    # Cleanup jobs only ever run in cloud (internal_jobs.router is cloud-only);
    # local must never expect heartbeats for jobs it never schedules, or
    # /health would report permanently degraded there.
    # Cloud Scheduler runs alerts and broker_backfill hourly (deploy/operations.json),
    # so the local 15-minute / 30-minute limits would report permanent
    # degradation here.
    _JOB_MAX_AGES["alerts"] = timedelta(hours=4)
    _JOB_MAX_AGES["broker_backfill"] = timedelta(hours=2)
    _JOB_MAX_AGES["rate_limit_cleanup"] = timedelta(hours=2)
    _JOB_MAX_AGES["account_deletion_cleanup"] = timedelta(hours=26)
    _JOB_MAX_AGES["billing_reconcile"] = timedelta(hours=26)
    from consistency_check import consistency_check_enabled

    if consistency_check_enabled():
        _JOB_MAX_AGES["consistency_check"] = timedelta(hours=26)
    from lifecycle_emails import lifecycle_emails_enabled

    if lifecycle_emails_enabled():
        _JOB_MAX_AGES["lifecycle_emails"] = timedelta(hours=26)

# The admin panel reuses the same freshness limits as /health.
app.state.job_max_ages = _JOB_MAX_AGES


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


@app.get("/livez")
def livez():
    """Process liveness for the Cloud Monitoring uptime check. Deliberately
    touches no database and sits outside /api (so the rate-limit gate skips
    it): /health's SELECT 1 every 5 minutes kept Neon awake around the clock
    and burned the compute quota. Dependency health stays on /health."""
    return {"status": "ok"}


def _provider_checks() -> dict[str, dict]:
    """Recent outcome of Yahoo, Brevo, Stripe and Firebase calls.

    Reads what the call sites recorded in `provider_health`; makes no outbound
    call and carries no key, address or error text.
    """
    import provider_health
    from emails.transport import BrevoTransport

    providers = {name: provider_health.snapshot(name) for name in provider_health.PROVIDERS}

    transport = getattr(getattr(app.state, "portfyl_mailer", None), "transport", None)
    if not isinstance(transport, BrevoTransport):
        providers["brevo"] = {"status": "disabled"}
    elif not transport.available():
        providers["brevo"] = {**providers["brevo"], "status": "degraded"}

    if not app.state.billing_config.enabled:
        providers["stripe"] = {"status": "disabled"}
    return providers


@app.get("/health")
def health(db=Depends(get_db)):
    """Cheap, dependency-aware service health without upstream network I/O."""
    from sqlalchemy import select, text
    from models import JobRun

    checks: dict[str, dict] = {"turnstile": turnstile.health_check(app.state.turnstile_config)}
    try:
        db.execute(text("SELECT 1"))
        checks["database"] = {"status": "ok"}
    except Exception as exc:
        checks["database"] = {
            "status": "error",
            "error_type": type(exc).__name__,
        }
        checks["scheduler"] = {"status": "unavailable"}
        return {"status": "degraded", "checks": checks}

    now = datetime.now(timezone.utc)
    rows = {
        row.job_name: row
        for row in db.scalars(select(JobRun).where(JobRun.job_name.in_(_JOB_MAX_AGES))).all()
    }
    jobs = {}
    scheduler_ok = True
    for name, max_age in _JOB_MAX_AGES.items():
        row = rows.get(name)
        if row is None:
            jobs[name] = {"status": "missing", "last_success_at": None}
            scheduler_ok = False
            continue
        last_success = _as_utc(row.last_success_at)
        fresh = now - last_success <= max_age
        jobs[name] = {
            "status": "ok" if fresh else "stale",
            "last_success_at": last_success.isoformat(),
        }
        scheduler_ok = scheduler_ok and fresh
    checks["scheduler"] = {
        "status": "ok" if scheduler_ok else "degraded",
        "jobs": jobs,
    }
    # Informational only: a provider outage must not flip the overall status
    # (the "Dependency health" alert watches it, and it is not Portfyl's fault).
    checks["providers"] = _provider_checks()
    return {
        "status": "ok" if scheduler_ok else "degraded",
        "checks": checks,
    }


# --- background pollers --------------------------------------------------------
# The app has no external scheduler, so asyncio tasks handle the recurring work:
#   * price alerts  â€” every ALERT_CHECK_INTERVAL_SECONDS (default 15 min),
#                     opt-out ALERT_POLLER_ENABLED=0
#   * broker sync   â€” 60 s heartbeat; jobs.autosync_tick runs the sync when the
#                     configured schedule says so (Settings â†’ Auto-sync
#                     schedule: daily at HH:MM â€” default 02:00 Europe/Prague,
#                     BROKER_SYNC_TIMEZONE overrides â€” or every N hours).
#                     Opt-out BROKER_AUTOSYNC_ENABLED=0; only connections whose
#                     auto_sync flag is on are synced (per-portfolio opt-in).
#                     Last-run is persisted, so a missed boundary (asleep at
#                     2 AM) catches up at the first tick after startup.
#   * dividends     â€” every DIVIDEND_NOTIFY_INTERVAL_SECONDS (default 12 h),
#                     opt-out DIVIDEND_NOTIFY_ENABLED=0; announces ex-dates due
#                     within DIVIDEND_NOTIFY_LEAD_DAYS (default 3), each at most
#                     once (dividend_notifications dedup table)
#   * broker backfill â€” BROKER_BACKFILL_INTERVAL_SECONDS heartbeat (default
#                     10 s); drains BrokerSyncRun rows created by a
#                     T212 connect/sync (see t212_sync.claim_or_create_run),
#                     independent of auto_sync/schedule. Opt-out
#                     BROKER_BACKFILL_ENABLED=0.
# Each tick uses its own DB session and swallows errors so a bad pass never
# takes the app down. While the process is asleep between ticks nothing fires â€”
# these are self-hosted convenience pollers, not low-latency feeds.
_BG_TASKS: list = []


def _run_periodic_pass(name: str, pass_fn, logger: logging.Logger) -> None:
    """One poller tick, run in a worker thread: the pass's sync database work
    between its awaits runs on that thread's own loop (private_loop), never
    on the server's event loop, so a slow query cannot stall requests."""
    from private_loop import run_on_private_loop

    token = correlation_id_var.set(f"job-{name}-{uuid.uuid4().hex[:8]}")
    db = SessionLocal()
    try:
        from jobs import clear_job_workspace_context, mark_job_succeeded

        try:
            happened = run_on_private_loop(pass_fn, db)
        finally:
            # The pass scoped the session to one workspace at a time; do not
            # let the last one outlive the pass.
            clear_job_workspace_context(db)
        mark_job_succeeded(db, name)
        db.commit()
        if happened:
            logger.info("%s pass: %d event(s)", name, len(happened))
    finally:
        correlation_id_var.reset(token)
        db.close()


async def _periodic_loop(name: str, pass_fn, interval: int, initial_delay: int):
    """Run `pass_fn(db)` every `interval` seconds, forever. `pass_fn`
    returns a list of things that happened (logged when non-empty)."""
    import asyncio as _asyncio

    logger = logging.getLogger(f"portfyl.{name}")
    delay = initial_delay
    while True:
        try:
            await _asyncio.sleep(delay)
            delay = interval
            await _asyncio.to_thread(_run_periodic_pass, name, pass_fn, logger)
        except _asyncio.CancelledError:
            break
        except Exception:
            logger.exception("%s pass failed", name)


@app.on_event("startup")
async def _start_background_pollers():
    schema_db = SessionLocal()
    try:
        assert_alembic_head(schema_db)
    finally:
        schema_db.close()

    if PORTFYL_EDITION is not Edition.LOCAL:
        # Cloud is multi-instance: an in-process asyncio timer would either
        # fire on every instance (duplicate syncs/alerts/notifications) or
        # need its own leader-election scheme. internal_jobs.router (mounted
        # below, cloud-only) replaces this with Cloud Scheduler-driven,
        # advisory-lock-guarded endpoints instead. The local edition is
        # always single-instance, so the simpler in-process timer stays.
        return

    import asyncio as _asyncio
    from jobs import (
        alert_check_all_workspaces,
        autosync_all_workspaces,
        broker_backfill_all_workspaces,
        dividend_notify_all_workspaces,
    )

    def _env_int(key: str, default: int) -> int:
        try:
            return int(os.environ.get(key, default))
        except ValueError:
            return default

    if os.environ.get("ALERT_POLLER_ENABLED", "1") == "1":
        interval = _env_int("ALERT_CHECK_INTERVAL_SECONDS", 900)
        _BG_TASKS.append(_asyncio.create_task(
            _periodic_loop("alerts", alert_check_all_workspaces, interval, initial_delay=interval)))

    if os.environ.get("BROKER_AUTOSYNC_ENABLED", "1") == "1":
        # 60 s heartbeat: each tick asks jobs.autosync_all_workspaces whether
        # each workspace's configured schedule is due; the sync itself runs
        # only then. Short initial delay so a restart quickly catches up on a
        # missed boundary (the persisted last-run makes early ticks safe).
        _BG_TASKS.append(_asyncio.create_task(
            _periodic_loop("autosync", autosync_all_workspaces, interval=60, initial_delay=300)))

    if os.environ.get("BROKER_BACKFILL_ENABLED", "1") == "1":
        # Independent of auto_sync and the sync schedule (plan Â§5.4) -- this
        # only drains BrokerSyncRun rows sync_transactions already created; it
        # never starts one itself. Short initial delay so a run started just
        # before a restart resumes promptly. The tick is short so a user who
        # just pressed Sync does not wait up to a minute for the first history
        # step; each tick costs a workspace enumeration, one due-runs query per
        # workspace and one job_runs update, and the interval is tunable via
        # BROKER_BACKFILL_INTERVAL_SECONDS.
        _BG_TASKS.append(_asyncio.create_task(
            _periodic_loop(
                "broker_backfill", broker_backfill_all_workspaces,
                interval=max(1, _env_int("BROKER_BACKFILL_INTERVAL_SECONDS", 10)),
                initial_delay=5,
            )))

    if os.environ.get("DIVIDEND_NOTIFY_ENABLED", "1") == "1":
        interval = _env_int("DIVIDEND_NOTIFY_INTERVAL_SECONDS", 43200)
        lead = _env_int("DIVIDEND_NOTIFY_LEAD_DAYS", 3)

        async def _dividend_pass(db, _lead=lead):
            return await dividend_notify_all_workspaces(db, lead_days=_lead)

        # Short initial delay (not a full interval): a restart shouldn't be able
        # to skip today's ex-date check â€” the dedup table makes early runs safe.
        _BG_TASKS.append(_asyncio.create_task(
            _periodic_loop("dividends", _dividend_pass, interval, initial_delay=300)))


@app.on_event("shutdown")
async def _stop_background_pollers():
    while _BG_TASKS:
        _BG_TASKS.pop().cancel()


# --- serve the built React SPA (production / same-origin) ---------------------
# In dev the Vite server on :5173 proxies `/api`; dist/ may therefore be absent.
# Public auth pages and protected app pages are both frontend routes, so every
# non-API path reaches the SPA shell and React decides what to render.
_DIST = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist"))
_ASSETS = os.path.join(_DIST, "assets")

# Files outside /assets have no content hash in their name (index.html,
# theme-init.js, logo.png), so browsers must revalidate them on every load or
# they keep an old index.html pointing at the previous deploy's bundles.
# The ETag FileResponse sets makes that revalidation a cheap 304. Which file a
# path gets -- a prerendered public page, a real file, or the noindex app
# shell -- and its indexing headers are decided in spa_serving.py.
def _spa_file_response(full_path: str, dist: str, *, host: str = "", query: str = "") -> Response:
    target = spa_serving.resolve(full_path, dist, host=host, query=query)
    if target.redirect:
        return RedirectResponse(target.redirect, status_code=301, headers=target.headers)
    if target.body is not None:
        return PlainTextResponse(target.body, media_type=target.media_type, headers=target.headers)
    if target.file:
        return FileResponse(target.file, headers=target.headers, status_code=target.status_code)
    raise HTTPException(status_code=404)


if os.path.isdir(_ASSETS):
    # Hashed file names: cached for a year, immutable (spa_serving.py).
    app.mount("/assets", spa_serving.ImmutableStaticFiles(directory=_ASSETS), name="assets")

if os.path.isdir(_DIST):
    # HEAD too: link checkers and some crawlers probe pages with it.
    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def spa_fallback(full_path: str, request: Request):
        # Never shadow the API / auth / health routes (they match first anyway).
        if full_path == "api" or full_path.startswith("api/") or full_path == "health":
            raise HTTPException(status_code=404)
        return _spa_file_response(
            full_path, _DIST, host=spa_serving.request_host(request.headers), query=request.url.query,
        )
