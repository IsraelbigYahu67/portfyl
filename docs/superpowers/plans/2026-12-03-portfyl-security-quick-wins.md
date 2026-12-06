---
plan_format: 1
title: "Security Quick Wins (wave 1) Implementation Plan"
status: in-progress
created: 2026-12-03
approved: 2026-12-04
updated: 2026-12-06
spec: 2026-12-03-portfyl-vibe-gaps-roadmap.md
phases:
  - name: "Task 1: cloud hides API docs and dev CORS"
    status: done
  - name: "Task 2: HSTS, X-Frame-Options, Permissions-Policy"
    status: done
  - name: "Task 3: safe XML parser"
    status: done
  - name: "Task 4: XLSX zip-bomb guard"
    status: done
  - name: "Task 5: audit event for data export"
    status: done
  - name: "Task 6: every /api route requires a session"
    status: done
  - name: "Task 7: supply-chain checks workflow"
    status: done
  - name: "Task 8: alerts for Stripe webhook failures"
    status: done
  - name: "Task 9: integrate, document, verify"
    status: done
needs_user:
  - "V cloudu aplikovat dvě nové alert policies (Stripe webhook, billing quarantine; ops(billing) 765ca9b)."
  - "Nastavit v branch protection jako povinné kontroly pip-audit, npm-audit a gitleaks."
  - "Po nasazení ověřit hlavičky (curl -I https://portfyl.com/: HSTS, X-Frame-Options, Permissions-Policy) a že v cloudu nejsou /docs a /openapi.json."
---
# Security Quick Wins (wave 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the cheap, code-only security and supply-chain gaps found by the 2026-12-03 audit (roadmap workstreams W1 + W2) without touching any hotspot.

**Architecture:** Eight independent tasks on disjoint files, each in its own worktree/branch, then one integration task. Cloud-only hardening keys off the existing `PORTFYL_EDITION` switch (`Edition.CLOUD` in `main.py`, the env mapping in `security_headers.py`). No migration, no new Python or npm dependency, no change to `ci.yml`.

**Tech Stack:** FastAPI/Starlette, stdlib `xml.etree` and `zipfile`, pytest, GitHub Actions, Google Cloud Monitoring alert-policy JSON.

**Spec:** `docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md` (W1, W2) and the audit `docs/research/2026-12-03-portfyl-audit-vibe-gaps.md` (items 3, 12, 21, 26, 29, 30, 31, 36, 46, 80, 126, 133).

## Global Constraints

- Hotspots are off limits in this wave: `backend/database.py`, `backend/alembic/versions/`, `backend/requirements*.txt`, `backend/requirements*.lock`, `frontend/package.json`, `.github/workflows/ci.yml`, `.env*`.
- No new dependency (no `defusedxml`): stdlib only.
- Endpoints that touch a `Session` stay plain `def` (see CLAUDE.md "Never run database work on the event loop").
- Each task: its own branch `sec/wave1-tN-<slug>` in its own worktree; never commit to `main`.
- Fast suite must pass from `backend/`: `python -m pytest tests/ -q --ignore=tests/postgres`.
- Do not edit `docs/architecture/hubs/*` or `docs/architecture/generated/*` in Tasks 1-8; Task 9 owns them.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A local developer on `http://localhost` must never receive HSTS (it would pin `localhost` to HTTPS in their browser) — pinned by `test_local_edition_never_sends_hsts` (Task 2).
- The Capacitor mobile app calls the cloud API from `https://localhost` / `capacitor://localhost`; dropping them breaks the app — pinned by `test_cloud_cors_allows_only_native_app_origins` (Task 1).
- A real XTB export must still import after the zip-bomb guard (false positive = users can't import) — pinned by `test_large_real_workbook_passes_the_guard` (Task 4).
- A DOCTYPE hidden behind a BOM, leading whitespace, or lowercase `<!doctype` must still be refused — pinned by `test_refuses_doctype_in_any_case_and_position` (Task 3).
- The export audit row must not leak portfolio data into `audit_logs` — pinned by `test_export_audit_metadata_holds_no_portfolio_data` (Task 5).

---

### Task 1: Cloud edition hides API docs and drops dev CORS origins

Audit 12 + CORS correction. `/docs`, `/redoc`, `/openapi.json` stay in local; in cloud they disappear (the SPA fallback then serves them like any unknown path). Cloud CORS keeps only the Capacitor origins plus `FRONTEND_ORIGIN`.

**Files:**
- Modify: `backend/main.py:53` (FastAPI constructor), `backend/main.py:125-137` (CORS origins)
- Test: `backend/tests/test_edition_routes.py`

**Interfaces:**
- Consumes: `PORTFYL_EDITION`, `Edition.CLOUD` already in `main.py`; test helper `_reload_main(monkeypatch, edition)`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Write the failing tests** (append to `test_edition_routes.py`)

```python
from fastapi.middleware.cors import CORSMiddleware

NATIVE_APP_ORIGINS = ["https://localhost", "capacitor://localhost"]
DEV_SERVER_ORIGINS = ["http://localhost:5173", "http://localhost:3000"]


def _cors_origins(app):
    (middleware,) = [m for m in app.user_middleware if m.cls is CORSMiddleware]
    return list(middleware.kwargs["allow_origins"])


def test_cloud_edition_hides_interactive_api_docs(monkeypatch):
    main = _reload_main(monkeypatch, "cloud")
    assert main.app.docs_url is None
    assert main.app.redoc_url is None
    assert main.app.openapi_url is None
    paths = {getattr(route, "path", None) for route in main.app.routes}
    assert {"/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"}.isdisjoint(paths)
    assert main.app.openapi()["paths"]  # schema still builds for the other tests


def test_local_edition_keeps_api_docs(monkeypatch):
    main = _reload_main(monkeypatch, "local")
    assert main.app.docs_url == "/docs"
    assert main.app.openapi_url == "/openapi.json"


def test_cloud_cors_allows_only_native_app_origins(monkeypatch):
    monkeypatch.delenv("FRONTEND_ORIGIN", raising=False)
    main = _reload_main(monkeypatch, "cloud")
    assert _cors_origins(main.app) == NATIVE_APP_ORIGINS


def test_local_cors_keeps_dev_server_origins(monkeypatch):
    monkeypatch.delenv("FRONTEND_ORIGIN", raising=False)
    main = _reload_main(monkeypatch, "local")
    assert _cors_origins(main.app) == DEV_SERVER_ORIGINS + NATIVE_APP_ORIGINS


@pytest.mark.parametrize("edition", ["local", "cloud"])
def test_frontend_origin_is_appended(monkeypatch, edition):
    monkeypatch.setenv("FRONTEND_ORIGIN", "https://a.example.test, https://b.example.test")
    main = _reload_main(monkeypatch, edition)
    assert _cors_origins(main.app)[-2:] == ["https://a.example.test", "https://b.example.test"]
```

(Import `pytest` if the file does not already.)

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && python -m pytest tests/test_edition_routes.py -q`
Expected: the cloud-docs and cloud-CORS tests FAIL; the local ones may already pass.

- [ ] **Step 3: Implement in `backend/main.py`**

Pass `docs_url=None, redoc_url=None, openapi_url=None` to `FastAPI(...)` only when `PORTFYL_EDITION is Edition.CLOUD`. Build `_cors_origins` as `DEV_SERVER_ORIGINS` (local only) + the two native-app origins + `FRONTEND_ORIGIN` entries, in that order. Update the comment above the list to say why cloud has no dev-server origins.

- [ ] **Step 4: Run the file and the whole fast suite**

Run: `cd backend && python -m pytest tests/test_edition_routes.py -q && python -m pytest tests/ -q --ignore=tests/postgres`
Expected: PASS. If another test fetched `/openapi.json` over HTTP in cloud, switch it to `main.app.openapi()`.

- [ ] **Step 5: Commit**

```bash
git add backend/main.py backend/tests/test_edition_routes.py
git commit -m "fix(security): hide API docs and dev CORS origins in the cloud edition"
```

---

### Task 2: HSTS, X-Frame-Options and Permissions-Policy on HTML

Audit 26. Same scope as today's middleware: HTML responses only (the browser learns HSTS from the first page load; JSON and assets stay untouched, so the existing "no security headers" tests stay true).

**Files:**
- Modify: `backend/security_headers.py:46-110`
- Test: `backend/tests/test_security_headers.py`

**Interfaces:**
- Consumes: `_make_app(env)` test helper, existing `_frame_ancestors(env)` edition logic (anything but an explicit `local` is treated as cloud).
- Produces: constants `HSTS_VALUE = "max-age=31536000; includeSubDomains"` and `PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=(), usb=()"` in `security_headers.py`.

- [ ] **Step 1: Write the failing tests**

```python
CLOUD_ENV = {"PORTFYL_EDITION": "cloud"}
LOCAL_ENV = {"PORTFYL_EDITION": "local"}


def test_cloud_html_gets_hsts_frame_and_permissions_headers():
    response = TestClient(_make_app(env=CLOUD_ENV)).get("/html")
    assert response.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["permissions-policy"] == "camera=(), microphone=(), geolocation=(), usb=()"


def test_unknown_edition_fails_closed_to_cloud_headers():
    response = TestClient(_make_app(env=NO_ENV)).get("/html")
    assert response.headers["x-frame-options"] == "DENY"
    assert "strict-transport-security" in response.headers


def test_local_edition_never_sends_hsts():
    response = TestClient(_make_app(env=LOCAL_ENV)).get("/html")
    assert "strict-transport-security" not in response.headers
    assert response.headers["x-frame-options"] == "SAMEORIGIN"
    assert response.headers["permissions-policy"] == "camera=(), microphone=(), geolocation=(), usb=()"


def test_json_response_gets_no_new_headers():
    response = TestClient(_make_app(env=CLOUD_ENV)).get("/api/data")
    for header in ("strict-transport-security", "x-frame-options", "permissions-policy"):
        assert header not in response.headers
```

No `preload` in HSTS: preload-list removal takes months; it can come later as a deliberate decision.

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && python -m pytest tests/test_security_headers.py -q`
Expected: the four new tests FAIL with `KeyError` / assertion errors.

- [ ] **Step 3: Implement**

Compute, once in `SecurityHeadersMiddleware.__init__`, whether the edition is local (reuse the edition parsing behind `_frame_ancestors`; extract a small `_is_local_edition(env) -> bool` and use it in both places). In `dispatch`, for `text/html` add `X-Frame-Options` (`SAMEORIGIN` local, `DENY` otherwise), `Permissions-Policy`, and `Strict-Transport-Security` only when not local. Update the class docstring.

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_security_headers.py -q`
Expected: PASS (old and new).

- [ ] **Step 5: Commit**

```bash
git add backend/security_headers.py backend/tests/test_security_headers.py
git commit -m "fix(security): HSTS, X-Frame-Options and Permissions-Policy on HTML"
```

---

### Task 3: One safe XML parser for every untrusted XML string

Audit 29 (XML part). `importers/formats/ibkr_flex.py` already refuses DOCTYPE/ENTITY inline; `routers/ibkr.py` parses IBKR responses at lines 98, 138, 171 and 314 without that guard. Move the guard into one helper and use it everywhere.

**Files:**
- Create: `backend/safe_xml.py`
- Modify: `backend/importers/formats/ibkr_flex.py:112-133`, `backend/routers/ibkr.py:98,138,171,314`
- Test: `backend/tests/test_safe_xml.py` (new), `backend/tests/test_ibkr_flex_import.py`

**Interfaces:**
- Produces:
  - `class UnsafeXmlError(xml.etree.ElementTree.ParseError)` — subclass, so every existing `except ET.ParseError` keeps working unchanged.
  - `def parse_untrusted_xml(text: str) -> xml.etree.ElementTree.Element` — raises `UnsafeXmlError` when `"<!DOCTYPE"` or `"<!ENTITY"` appears anywhere (case-insensitive), otherwise returns `ET.fromstring(text)` (a malformed document raises plain `ET.ParseError`).

- [ ] **Step 1: Write the failing tests** (`tests/test_safe_xml.py`)

```python
import xml.etree.ElementTree as ET

import pytest

from safe_xml import UnsafeXmlError, parse_untrusted_xml

BILLION_LAUGHS = (
    '<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol">'
    '<!ENTITY lol2 "&lol;&lol;&lol;&lol;">]><r>&lol2;</r>'
)


def test_parses_plain_xml():
    root = parse_untrusted_xml('<FlexQueryResponse><a x="1"/></FlexQueryResponse>')
    assert root.find("a").get("x") == "1"


@pytest.mark.parametrize("text", [
    BILLION_LAUGHS,
    "<!doctype r><r/>",
    "﻿  <!DOCTYPE r><r/>",
    '<r><!ENTITY x "y"></r>',
])
def test_refuses_doctype_in_any_case_and_position(text):
    with pytest.raises(UnsafeXmlError):
        parse_untrusted_xml(text)


def test_unsafe_error_is_a_parse_error_for_existing_handlers():
    assert issubclass(UnsafeXmlError, ET.ParseError)


def test_malformed_xml_still_raises_parse_error():
    with pytest.raises(ET.ParseError):
        parse_untrusted_xml("<r>")
```

Add to `tests/test_ibkr_flex_import.py` (router guard, all four call sites go through the helper):

```python
from routers import ibkr as ibkr_router

@pytest.mark.parametrize("parse", [ibkr_router._parse_balance, ibkr_router._parse_options_trades])
def test_router_parsers_refuse_doctype(parse):
    with pytest.raises(ET.ParseError):
        parse('<!DOCTYPE r [<!ENTITY a "b">]><FlexQueryResponse/>')
```

Keep the existing Flex importer DOCTYPE behaviour green: `parse_flex_statement` still reports `"Flex XML must not contain a DOCTYPE or entity declarations"`, `flex_account_ids` still returns `[]`.

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && python -m pytest tests/test_safe_xml.py tests/test_ibkr_flex_import.py -q`
Expected: FAIL (`ModuleNotFoundError: safe_xml`, router tests not raising).

- [ ] **Step 3: Implement `backend/safe_xml.py`, then switch the callers**

Module docstring: why (XXE / entity expansion; stdlib expat already blocks external entities and newer expat limits expansion, this is defence in depth that refuses the whole class). In `ibkr_flex.py` replace the two inline `upper` checks with the helper (catch `UnsafeXmlError` before `ET.ParseError` in `parse_flex_statement` to keep its message). In `routers/ibkr.py` replace the four `ET.fromstring` calls.

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_safe_xml.py tests/test_ibkr_flex_import.py tests/test_ibkr_flex_retry.py tests/test_ibkr_ledger_sync.py -q`
Expected: PASS. Then `grep -rn "ET.fromstring" backend --include=*.py | grep -v tests/` lists only `safe_xml.py`.

- [ ] **Step 5: Commit**

```bash
git add backend/safe_xml.py backend/importers/formats/ibkr_flex.py backend/routers/ibkr.py backend/tests/test_safe_xml.py backend/tests/test_ibkr_flex_import.py
git commit -m "fix(security): one DOCTYPE-refusing XML parser for all IBKR XML"
```

---

### Task 4: XLSX zip-bomb guard before openpyxl

Audit 29 (archive part). Uploads are capped at 5 MiB (`portfolio.py:62`), but a 5 MiB XLSX can declare gigabytes once unzipped, and `xtb._detect` opens every `PK` upload with openpyxl. Check the zip directory first: `zipfile` refuses to yield more than an entry's declared `file_size` (a size/CRC mismatch raises `BadZipFile`), so checking declared sizes is enough.

**Files:**
- Create: `backend/importers/archive_limits.py`
- Modify: `backend/importers/formats/xtb.py:48-77`
- Test: `backend/tests/test_archive_limits.py` (new), `backend/tests/test_xtb_import.py`

**Interfaces:**
- Produces (in `importers/archive_limits.py`):
  - `MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024`, `MAX_XLSX_ENTRIES = 1000`, `MAX_XLSX_RATIO = 200`
  - `class ArchiveTooLargeError(ValueError)`
  - `def check_xlsx_archive(content: bytes, *, max_total: int = MAX_XLSX_UNCOMPRESSED_BYTES, max_entries: int = MAX_XLSX_ENTRIES, max_ratio: int = MAX_XLSX_RATIO) -> None` — raises `ArchiveTooLargeError` when the summed declared `file_size` exceeds `max_total`, entries exceed `max_entries`, or any entry's `file_size / max(compress_size, 1)` exceeds `max_ratio`; raises `zipfile.BadZipFile` for a non-zip.
  - `def looks_like_xlsx(content: bytes) -> bool` — `True` when the zip directory lists `xl/workbook.xml` (reads names only, decompresses nothing; `False` for a non-zip).

- [ ] **Step 1: Write the failing tests**

`tests/test_archive_limits.py`:

```python
import io
import zipfile

import pytest

from importers.archive_limits import ArchiveTooLargeError, check_xlsx_archive, looks_like_xlsx


def _zip(entries):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_small_archive_passes():
    check_xlsx_archive(_zip({"xl/workbook.xml": b"<workbook/>"}))


def test_total_uncompressed_size_is_capped():
    content = _zip({"xl/workbook.xml": b"<w/>", "xl/big.xml": b"a" * 5000})
    with pytest.raises(ArchiveTooLargeError):
        check_xlsx_archive(content, max_total=4096, max_ratio=10_000)


def test_compression_ratio_is_capped():
    content = _zip({"xl/worksheets/sheet1.xml": b"\0" * 1_000_000})
    with pytest.raises(ArchiveTooLargeError):
        check_xlsx_archive(content)


def test_entry_count_is_capped():
    content = _zip({f"xl/{i}.xml": b"x" for i in range(11)})
    with pytest.raises(ArchiveTooLargeError):
        check_xlsx_archive(content, max_entries=10)


def test_looks_like_xlsx_reads_names_only():
    assert looks_like_xlsx(_zip({"xl/workbook.xml": b"<w/>"}))
    assert not looks_like_xlsx(_zip({"readme.txt": b"hi"}))
    assert not looks_like_xlsx(b"not a zip")
```

Append to `tests/test_xtb_import.py`:

```python
from importers.archive_limits import ArchiveTooLargeError


def _always_too_large(content, **_):
    raise ArchiveTooLargeError("too large")


def test_zip_bomb_is_detected_as_xtb_and_reported_not_opened(monkeypatch):
    monkeypatch.setattr(xtb, "check_xlsx_archive", _always_too_large)
    file = _workbook(ROWS)
    assert xtb.FORMAT.detect(file) is True
    result = xtb.FORMAT.parse(file, RESOLVER)
    assert result.rows == []
    assert result.errors == ["XLSX file is too large when unpacked (limit 100 MB)"]


def test_large_real_workbook_passes_the_guard():
    rows = [[i, "Deposit", datetime(2025, 1, 2, 9, 0), "Deposit", None, 10] for i in range(20_000)]
    file = _workbook(rows)
    assert xtb.FORMAT.detect(file) is True
    assert not xtb.FORMAT.parse(file, RESOLVER).errors
```

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && python -m pytest tests/test_archive_limits.py tests/test_xtb_import.py -q`
Expected: FAIL (`ModuleNotFoundError: importers.archive_limits`).

- [ ] **Step 3: Implement**

`archive_limits.py` per the interface. In `xtb.py`: import `check_xlsx_archive`, `looks_like_xlsx`, `ArchiveTooLargeError` at module level (so the test can monkeypatch `xtb.check_xlsx_archive`). `_detect`: after the `PK` check, run the guard; on `ArchiveTooLargeError` return `looks_like_xlsx(content)` without calling openpyxl; on `BadZipFile` return `False`. `_parse`: run the guard first; on `ArchiveTooLargeError` append the exact error string above and return the empty result.

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_archive_limits.py tests/test_xtb_import.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/importers/archive_limits.py backend/importers/formats/xtb.py backend/tests/test_archive_limits.py backend/tests/test_xtb_import.py
git commit -m "fix(security): refuse zip-bomb XLSX uploads before openpyxl opens them"
```

---

### Task 5: Audit event when workspace data is exported

Audit 36 + 21. Broker connection create/rotate/delete is already audited; the full-data export is not. Rate limiting the export needs new required cloud env vars, so it is deferred to roadmap W3.

**Files:**
- Modify: `backend/routers/account.py:73-88`
- Test: `backend/tests/test_account_export.py`

**Interfaces:**
- Consumes: `record_audit_event(db, *, actor_user_id, action, workspace_id=None, target_type=None, target_id=None, metadata=None)` from `backend/audit.py` (stages the row, caller commits); `EXPORT_SCHEMA_VERSION` from `workspace_export.py`; model `AuditLog` (`audit_logs`).
- Produces: audit action string `"account.data.exported"` (naming follows `account.deletion.cancelled`).

- [ ] **Step 1: Write the failing tests** (append to `test_account_export.py`)

```python
from models import AuditLog
from workspace_export import EXPORT_SCHEMA_VERSION


def _export_audit_rows(db_session):
    return db_session.query(AuditLog).filter(AuditLog.action == "account.data.exported").all()


def test_export_is_audited_once_per_download(db_session, request_context):
    export_workspace_data(db_session, request_context)
    (row,) = _export_audit_rows(db_session)
    assert row.actor_user_id == request_context.user.id
    assert row.workspace_id == request_context.workspace.id
    assert row.target_type == "workspace"
    assert row.target_id == str(request_context.workspace.public_id)


def test_export_audit_metadata_holds_no_portfolio_data(db_session, request_context):
    _seed_export_rows(db_session, request_context)
    export_workspace_data(db_session, request_context)
    (row,) = _export_audit_rows(db_session)
    assert row.event_metadata == {"schema_version": EXPORT_SCHEMA_VERSION}


def test_exported_file_does_not_contain_its_own_audit_row(db_session, request_context):
    payload = json.loads(export_workspace_data(db_session, request_context).body)
    assert "account.data.exported" not in json.dumps(payload)
```

- [ ] **Step 2: Run to verify they fail**

Run: `cd backend && python -m pytest tests/test_account_export.py -q`
Expected: the new tests FAIL (no rows).

- [ ] **Step 3: Implement**

In `export_workspace_data`, after `build_workspace_export(...)` (so the file never contains its own row), call `record_audit_event(..., action="account.data.exported", target_type="workspace", target_id=str(context.workspace.public_id), metadata={"schema_version": EXPORT_SCHEMA_VERSION})`, then `db.commit()`, then return the response. The endpoint stays a plain `def`.

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_account_export.py tests/test_audit.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/routers/account.py backend/tests/test_account_export.py
git commit -m "feat(audit): record workspace data exports"
```

---

### Task 6: Every `/api` route requires a session unless allow-listed

Hardening for audit 12/33: today nothing stops a new route from forgetting `get_request_context`. Mirror `tests/test_csrf_coverage.py` (subprocess per edition, the same `_CLOUD_IMPORT_ENV`, the same `api_routes()` walker that understands lazy included routers).

**Files:**
- Create: `backend/tests/test_auth_coverage.py`

**Interfaces:**
- Consumes: `tenancy.get_request_context`; the `_INSPECT` / `api_routes` / `calls` pattern from `test_csrf_coverage.py` (copy it, do not import the other test module).
- Produces: `PUBLIC_API_ROUTES: dict[str, str]` — key `"<METHOD> <path>"`, value = one-line reason it is public and what protects it.

- [ ] **Step 1: Write the test**

The subprocess prints `{"checked": n, "routes": [{"key": "GET /api/x", "authenticated": bool}]}` for every `/api` route and method, where `authenticated` means `get_request_context` is among the recursive dependency calls. Assertions:

```python
@pytest.mark.parametrize("edition", ["local", "cloud"])
def test_every_api_route_requires_a_session_or_is_allow_listed(edition):
    report = _inspect(edition)
    assert report["checked"] > 50
    unauthenticated = {r["key"] for r in report["routes"] if not r["authenticated"]}
    assert unauthenticated - set(PUBLIC_API_ROUTES) == set()


def test_allow_list_has_no_stale_entries():
    seen = {r["key"] for edition in ("local", "cloud") for r in _inspect(edition)["routes"]}
    assert set(PUBLIC_API_ROUTES) - seen == set()
```

- [ ] **Step 2: Run it with an empty `PUBLIC_API_ROUTES`**

Run: `cd backend && python -m pytest tests/test_auth_coverage.py -q`
Expected: FAIL listing the unauthenticated routes.

- [ ] **Step 3: Build the allow-list by reading each listed route's code**

Add a route only after reading its handler and confirming it is meant to be public and has its own protection (expected kinds: `/api/auth/*` session bootstrap, the two auth e-mail endpoints, the Stripe webhook (signature), `/api/internal/*` jobs (scheduler OIDC), capabilities/health if public). Write the protection in the reason, e.g. `"POST /api/billing/webhook": "Stripe signature verified in the handler"`. **If a route is public by mistake, do not allow-list it: stop and report it as a security finding** (it needs its own fix and review).

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_auth_coverage.py tests/test_csrf_coverage.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/tests/test_auth_coverage.py
git commit -m "test(security): every /api route needs a session unless allow-listed"
```

---

### Task 7: Supply-chain checks in a separate workflow

Audit 3, 30, 31, 46, 80. A new workflow file, so `ci.yml` (hotspot) is untouched. Dependabot only for npm and GitHub Actions: it cannot regenerate our `uv pip compile --universal --generate-hashes` lock, so Python is covered by a weekly `pip-audit` instead.

**Files:**
- Create: `.github/workflows/security.yml`, `.github/dependabot.yml`, `docs/operations/dependency-policy.md`

**Interfaces:**
- Consumes: `backend/requirements.lock`, `backend/requirements-dev.lock`, `frontend/package-lock.json`.
- Produces: three CI jobs named `pip-audit`, `npm-audit`, `gitleaks` (Task 9 lists them for branch protection).

- [ ] **Step 1: Write `.github/workflows/security.yml`**

Triggers: `push` to `main`, `pull_request`, `schedule: - cron: "17 6 * * 1"` (Monday), `workflow_dispatch`. `permissions: contents: read`. Action versions follow `ci.yml`'s convention (`actions/checkout@v4`, `actions/setup-python@v5`, `actions/setup-node@v4`).
- `pip-audit`: Python 3.12; `python -m pip install pip-audit==<latest release, exact pin>`; run `pip-audit -r backend/requirements.lock -r backend/requirements-dev.lock --disable-pip`.
- `npm-audit`: Node 22; in `frontend/` run `npm audit --omit=dev --audit-level=high`, then `npm audit --audit-level=critical` (no install needed; it reads `package-lock.json`).
- `gitleaks`: checkout with `fetch-depth: 0`; `gitleaks/gitleaks-action@v2` with `GITHUB_TOKEN`.

- [ ] **Step 2: Write `.github/dependabot.yml`**

`version: 2`; ecosystems `npm` (directory `/frontend`) and `github-actions` (directory `/`), `schedule.interval: weekly`, `open-pull-requests-limit: 5`, one group per ecosystem for `minor` + `patch` updates. A comment at the top says why there is no `pip` entry.

- [ ] **Step 3: Run the same checks locally**

From the repo root: `python -m pip install pip-audit==<pin>`, then `pip-audit -r backend/requirements.lock -r backend/requirements-dev.lock --disable-pip`; and `cd frontend && npm audit --omit=dev --audit-level=high`.
Expected: exit 0, or a list of findings. **Findings are not fixed in this task** (that touches lock hotspots): record each in the PR description and in Task 9's report; the workflow is still committed so the next lock-owning task sees them.
If gitleaks is runnable locally (`gitleaks detect --source . -v`), run it. A hit on the expired one-time `oobCode` in `.playwright-mcp` (commit f54d641) goes into `.gitleaksignore` by fingerprint, with a comment; any other hit stops the task and is reported.

- [ ] **Step 4: Write `docs/operations/dependency-policy.md`**

A short checklist for adding any new Python or npm package (audit 30, slopsquatting): the exact name exists on PyPI/npm and is the project you meant (take the name from the project's official docs, not from an AI answer); older than 90 days, more than one release, active repository; check downloads and maintainers; add it to the spec file and regenerate the lock with the CLAUDE.md commands, never `pip install` ad hoc; one lock-changing task at a time. End with `## Related` linking `[[Secrets and security]]` and `[[Testing]]`.

- [ ] **Step 5: Validate YAML and commit**

Run: `python -c "import yaml,sys;[yaml.safe_load(open(p)) for p in sys.argv[1:]]" .github/workflows/security.yml .github/dependabot.yml` (if PyYAML is missing, skip and rely on the PR run).
Expected: no output.

```bash
git add .github/workflows/security.yml .github/dependabot.yml docs/operations/dependency-policy.md
git commit -m "ci(security): pip-audit, npm audit, gitleaks and Dependabot"
```

---

### Task 8: Alerts for Stripe webhook failures and billing quarantine

Completes audit 126 (only the alert was missing) and the alert half of 133. Today these only reach the logs: `stripe_webhook_quarantined`, `stripe_webhook_unmapped`, `checkout_confirm_quarantined`, `change_plan_quarantined` (`routers/billing.py`) and `billing_reconcile_quarantined` (`billing_sync.py:297`). Logs are plain text (`RedactingFormatter`), so `textPayload` filters work, exactly like the existing "T212 history import blocked" policy.

**Files:**
- Modify: `deploy/monitoring-policies.json` (append two policies), `deploy/cloudrun.md` (Stripe Managed Payments section: one paragraph on applying them)
- Test: `backend/tests/test_monitoring_policies.py` (new)

**Interfaces:**
- Produces: policies with `displayName` `"Portfyl billing sync quarantined"` and `"Stripe webhook rejected"`.

- [ ] **Step 1: Write the failing test**

```python
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICIES = json.loads((ROOT / "deploy" / "monitoring-policies.json").read_text(encoding="utf-8"))
BILLING_SOURCES = [ROOT / "backend" / "routers" / "billing.py", ROOT / "backend" / "billing_sync.py"]


def _policy(name):
    (policy,) = [p for p in POLICIES if p["displayName"] == name]
    return policy


def test_every_policy_notifies_and_documents():
    for policy in POLICIES:
        assert policy["notificationChannels"] == ["__NOTIFICATION_CHANNEL__"]
        assert policy["documentation"]["content"].strip()


def test_quarantine_alert_covers_every_billing_error_log_key():
    keys = set()
    for source in BILLING_SOURCES:
        keys |= set(re.findall(r'\.error\(\s*"([a-z_]+)', source.read_text(encoding="utf-8")))
    assert keys >= {"stripe_webhook_quarantined", "billing_reconcile_quarantined"}
    log_filter = _policy("Portfyl billing sync quarantined")["conditions"][0]["conditionMatchedLog"]["filter"]
    for key in keys:
        assert key in log_filter


def test_webhook_alert_watches_the_webhook_path_for_4xx_and_5xx():
    log_filter = _policy("Stripe webhook rejected")["conditions"][0]["conditionMatchedLog"]["filter"]
    assert 'httpRequest.requestUrl:"/api/billing/webhook"' in log_filter
    assert "httpRequest.status>=400" in log_filter
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd backend && python -m pytest tests/test_monitoring_policies.py -q`
Expected: the two billing tests FAIL (`ValueError: not enough values to unpack`).

- [ ] **Step 3: Add the two policies**

Copy the shape of "T212 history import blocked" (`conditionMatchedLog`, `notificationRateLimit.period: "300s"`, `autoClose: "1800s"`).
- **Portfyl billing sync quarantined**: filter `resource.type="cloud_run_revision" AND resource.labels.service_name="portfyl" AND textPayload=~"(stripe_webhook_quarantined|stripe_webhook_unmapped|checkout_confirm_quarantined|change_plan_quarantined|billing_reconcile_quarantined)"`; `labelExtractors.subscription`: `REGEXP_EXTRACT(textPayload, "subscription=(\\S+)")`. Documentation: what each key means, that the user's entitlement may now differ from Stripe, look the subscription up in the Stripe dashboard, fix the mapping, re-run reconcile; never paste card or personal data into the incident.
- **Stripe webhook rejected**: filter `resource.type="cloud_run_revision" AND resource.labels.service_name="portfyl" AND log_id("run.googleapis.com/requests") AND httpRequest.requestUrl:"/api/billing/webhook" AND httpRequest.status>=400`. Documentation: 400 usually means a wrong `STRIPE_WEBHOOK_SECRET` after rotation, 5xx means our handler failed; Stripe retries for 3 days, so fix it before then and check the webhook attempts in the Stripe dashboard.

In `deploy/cloudrun.md`, Stripe section: the two policies come from `deploy/monitoring-policies.json` and are applied the same way as the others (point to the apply instructions in `docs/operations/scheduler-monitoring.md`), before `PORTFYL_BILLING_ENABLED=1`.

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_monitoring_policies.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add deploy/monitoring-policies.json deploy/cloudrun.md backend/tests/test_monitoring_policies.py
git commit -m "ops(billing): alert on Stripe webhook rejections and billing quarantine"
```

---

### Task 9: Integrate, document, verify (sequential, after Tasks 1-8)

**Files:**
- Modify: `docs/architecture/hubs/Secrets and security.md`, `docs/architecture/hubs/Billing and Stripe.md`, `docs/architecture/hubs/Edition boundary.md`, `docs/research/2026-12-03-portfyl-audit-vibe-gaps.md`
- Regenerate: `docs/architecture/generated/` (script only)

- [x] **Step 1: Merge the eight branches** into one integration branch `integrate/sec-wave1` (from current `main`), resolving conflicts locally.

- [x] **Step 2: Run everything**

Run: `cd backend && python -m pytest tests/ -q --ignore=tests/postgres` (Python 3.12; 3.14 too if available), then `docker compose -f deploy/docker-compose.postgres-test.yml up -d --wait` and `python -m pytest tests/postgres/ -q` (Tasks 5 and 6 touch audit/auth paths the matrix covers). The frontend is unchanged, so no frontend run is needed.
Expected: all PASS. Stop the test container afterwards.

**Result (2026-12-06, on main 8d822ee, Python 3.12.13, disposable PostgreSQL 16 container, torn down afterwards):** backend fast suite 3002 passed, 0 failed; `tests/postgres/` 535 passed, 0 failed; frontend (run although unchanged by this wave): `npm test` 230 files passed / 1 skipped (2462 tests passed / 6 skipped), `npm run test:cloud` 231 files / 2467 tests passed, `npm run build` and `npm run build:cloud` both exit 0. Python 3.14 was not run. `alembic heads` = `0031_session_country` = `EXPECTED_ALEMBIC_HEAD`; `build_obsidian_architecture.py --verify` exit 0; `--report` shows no orphan or broken link caused by this wave.

- [x] **Step 3: Update hubs and the audit**

Hubs, one line each: Secrets and security (safe XML helper, archive limits, HSTS/XFO/Permissions-Policy, auth-coverage test, security workflow, dependency policy); Billing and Stripe (the two alerts); Edition boundary (cloud has no API docs and no dev CORS origins). Audit doc: a dated "Opraveno ve vlně 1" note under items 12, 26, 29, 36, 3/31/80, plus the three planning corrections from the roadmap (broker connections already audited, Flex importer already guarded, Capacitor origins required).

- [x] **Step 4: Regenerate and verify the architecture map**

Run: `python scripts/build_obsidian_architecture.py && python scripts/build_obsidian_architecture.py --verify && python scripts/build_obsidian_architecture.py --report`
Expected: `--verify` exits 0; the report shows no new broken links or orphans.

- [x] **Step 5: Commit, then report**

```bash
git add docs/
git commit -m "docs: security wave 1 in hubs, audit and architecture map"
```

Report to the user: what shipped; any pip-audit/npm-audit findings (input for the next lock-owning task); owner steps left in the cloud: apply the two alert policies; mark `pip-audit`, `npm-audit`, `gitleaks` as required checks in branch protection; after deploy, `curl -sI https://portfyl.com/` shows exactly one `strict-transport-security` header (Cloudflare may add its own; keep one) and `https://portfyl.com/docs` no longer shows Swagger.

## Related

- Hub: [[Secrets and security]] · [[Billing and Stripe]] · [[Edition boundary]] · [[Testing]]
- Roadmap: [[2026-12-03-portfyl-vibe-gaps-roadmap]] · Audit: [[2026-12-03-portfyl-audit-vibe-gaps]]
