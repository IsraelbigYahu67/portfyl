"""Tests for the off-site database backup (deploy/backup/offsite-backup.sh,
deploy/setup-offsite-backup.ps1, the monitoring policy).

Most tests are static or run the script's URL parsing with a local ``sh``.
``TestInDocker`` runs the real script in the official postgres alpine image
against a throwaway PostgreSQL container; it only runs when
``PORTFYL_BACKUP_DOCKER_TESTS=1`` and Docker is reachable. It creates its own
uniquely named network and containers and removes only those.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "deploy" / "backup" / "offsite-backup.sh"
SETUP = ROOT / "deploy" / "setup-offsite-backup.ps1"
POLICIES = json.loads((ROOT / "deploy" / "monitoring-policies.json").read_text(encoding="utf-8"))

# Must equal $JobShellCommand in setup-offsite-backup.ps1 and the one in the doc.
JOB_SHELL_COMMAND = (
    "echo $PORTFYL_BACKUP_SCRIPT_B64 | base64 -d > /tmp/portfyl-backup.sh && sh /tmp/portfyl-backup.sh"
)


# --------------------------------------------------------------------------- static checks


def test_script_has_lf_endings_and_strict_mode():
    raw = SCRIPT.read_bytes()
    assert b"\r" not in raw, "the script runs in a Linux container and must keep LF endings"
    text = raw.decode("utf-8")
    assert text.startswith("#!/bin/sh\n")
    assert "\nset -eu\n" in text


def test_script_never_prints_or_traces_the_database_url():
    text = SCRIPT.read_text(encoding="utf-8")
    assert not re.search(r"^\s*set\s+-\S*x", text, re.M), "set -x would print secrets"
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        if "DATABASE_URL" in line:
            assert not re.search(r"\b(echo|printf)\b", line), line
    # The URL is split into PG* variables and removed from the environment.
    assert "unset DATABASE_URL" in text
    # No password or URL ever goes on a command line.
    assert not re.search(r"pg_dump[^\n]*(postgres(ql)?://|\$PGPASSWORD|\$DATABASE_URL)", text)


def test_script_fits_into_one_environment_variable():
    encoded = base64.b64encode(SCRIPT.read_bytes()).decode("ascii")
    assert len(encoded) < 20000
    assert re.fullmatch(r"[A-Za-z0-9+/=]+", encoded)  # no comma or quote for gcloud


def test_setup_script_is_ascii_and_uses_the_same_job_command():
    raw = SETUP.read_bytes()
    raw.decode("ascii")  # Windows PowerShell 5.1 reads BOM-less files as ANSI
    text = raw.decode("ascii")
    assert f"$JobShellCommand = '{JOB_SHELL_COMMAND}'" in text
    assert "SupportsShouldProcess = $true" in text
    assert "--set-env-vars" not in text, "the script travels in --env-vars-file, not on the command line"


def test_setup_script_enforces_the_bucket_promises():
    text = SETUP.read_text(encoding="ascii")
    for flag in (
        "--uniform-bucket-level-access",
        "--public-access-prevention",
        "--soft-delete-duration=0",
        "--no-versioning",
        "--lifecycle-file=",
    ):
        assert flag in text, flag
    match = re.search(r"\[int\]\$LifecycleAgeDays = (\d+)", text)
    assert match and 1 <= int(match.group(1)) <= 6, "age 6 days leaves a day for lifecycle lag"
    # Reads the settings back and refuses to schedule when they are wrong.
    assert "softDeletePolicy" in text and "publicAccessPrevention" in text
    assert "Refusing to create the job or the schedule" in text
    # The manual run happens before the scheduler trigger is created.
    assert text.index('"run", "jobs", "execute"') < text.index('"scheduler", "jobs", "create", "http"')
    # No project-wide roles.
    assert "projects add-iam-policy-binding" not in text and "projects\", \"add-iam" not in text


def test_script_prune_threshold_leaves_room_under_seven_days():
    text = SCRIPT.read_text(encoding="utf-8")
    hours = int(re.search(r"BACKUP_PRUNE_AFTER_HOURS:-(\d+)", text).group(1))
    # A daily run deletes at the first run that finds the file older than this,
    # so the worst case is hours + 24 plus a little scheduling jitter.
    assert hours + 24 < 7 * 24


def _policy():
    (policy,) = [p for p in POLICIES if p["displayName"] == "Portfyl off-site backup failed"]
    return policy


def test_backup_failure_policy_watches_this_job_for_errors():
    policy = _policy()
    assert policy["notificationChannels"] == ["__NOTIFICATION_CHANNEL__"]
    (condition,) = policy["conditions"]
    log_filter = condition["conditionMatchedLog"]["filter"]
    job = re.search(r'\$JobName = "([^"]+)"|\[string\]\$JobName = "([^"]+)"', SETUP.read_text(encoding="ascii"))
    job_name = job.group(1) or job.group(2)
    assert f'resource.labels.job_name="{job_name}"' in log_filter
    assert 'resource.type="cloud_run_job"' in log_filter
    assert "severity>=ERROR" in log_filter
    doc = policy["documentation"]["content"]
    # Honest about what is not covered.
    assert "missed" in doc.lower() or "never starts" in doc.lower()


def test_scheduler_error_policy_already_covers_the_trigger_job_name():
    # The trigger is named like the job, so the existing "portfyl-" scheduler policy sees a failed trigger call.
    (policy,) = [p for p in POLICIES if p["displayName"] == "Portfyl scheduler execution error"]
    assert '^portfyl-' in policy["conditions"][0]["conditionMatchedLog"]["filter"]
    assert re.search(r'\[string\]\$JobName = "portfyl-', SETUP.read_text(encoding="ascii"))


# --------------------------------------------------------------------------- URL parsing with a local sh


def _find_sh() -> str | None:
    found = shutil.which("sh")
    if found:
        return found
    for candidate in (r"C:\Program Files\Git\bin\sh.exe", r"C:\Program Files\Git\usr\bin\sh.exe"):
        if os.path.exists(candidate):
            return candidate
    return None


SH = _find_sh()
needs_sh = pytest.mark.skipif(SH is None, reason="no POSIX sh available")


def _parse(url: str) -> dict[str, str]:
    program = (
        f'OFFSITE_BACKUP_SOURCE_ONLY=1 . "{SCRIPT.as_posix()}"; '
        'parse_database_url "$URL_UNDER_TEST"; env | grep "^PG"'
    )
    done = subprocess.run(
        [SH, "-c", program],
        env={**os.environ, "URL_UNDER_TEST": url},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert done.returncode == 0, done.stderr
    return dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)


@needs_sh
def test_parse_psycopg_url_with_special_characters_and_query():
    env = _parse(
        "postgresql+psycopg://own%40er:P%40ss%3Aw%2Frd%3F%23%26%3D%2B%25%20x@"
        "ep-cool-123456-pooler.eu-central-1.aws.neon.tech:5433/neon%20db"
        "?sslmode=require&channel_binding=require&connect_timeout=7&application_name=x%20y&unknown=1"
    )
    assert env["PGHOST"] == "ep-cool-123456.eu-central-1.aws.neon.tech"  # pooler dropped
    assert env["PGPORT"] == "5433"
    assert env["PGUSER"] == "own@er"
    assert env["PGPASSWORD"] == "P@ss:w/rd?#&=+% x"
    assert env["PGDATABASE"] == "neon db"
    assert env["PGSSLMODE"] == "require"
    assert env["PGCHANNELBINDING"] == "require"
    assert env["PGCONNECT_TIMEOUT"] == "7"
    assert env["PGAPPNAME"] == "x y"


@needs_sh
def test_parse_plain_url_defaults():
    env = _parse("postgresql://neondb_owner:pw@ep-a-b-123.c-2.aws.neon.tech/neondb")
    assert env["PGHOST"] == "ep-a-b-123.c-2.aws.neon.tech"
    assert env["PGPORT"] == "5432"
    assert env["PGSSLMODE"] == "require"  # safe default when the URL names none
    assert env["PGPASSFILE"] == "/dev/null"


@needs_sh
@pytest.mark.parametrize(
    "url",
    ["mysql://u:p@h/db", "postgresql://u:p@h", "postgresql://h/db", "postgresql://:p@h/db", "postgresql://u:p@[::1]/db"],
)
def test_parse_rejects_malformed_urls_without_echoing_them(url):
    program = f'OFFSITE_BACKUP_SOURCE_ONLY=1 . "{SCRIPT.as_posix()}"; parse_database_url "$URL_UNDER_TEST"'
    done = subprocess.run([SH, "-c", program], env={**os.environ, "URL_UNDER_TEST": url}, capture_output=True, text=True, timeout=30)
    assert done.returncode != 0
    assert "offsite_backup_failed" in done.stderr
    assert ":p@" not in done.stderr + done.stdout


# --------------------------------------------------------------------------- real run in Docker


def _docker_ready() -> bool:
    if os.environ.get("PORTFYL_BACKUP_DOCKER_TESTS") != "1" or shutil.which("docker") is None:
        return False
    return subprocess.run(["docker", "info"], capture_output=True).returncode == 0


needs_docker = pytest.mark.skipif(not _docker_ready(), reason="set PORTFYL_BACKUP_DOCKER_TESTS=1 with Docker running")

PG_IMAGE = "postgres:18-alpine"
OLD_IMAGE = "postgres:16-alpine"
OWNER = "owner_bypass"
OWNER_PASSWORD = "P@ss:w/rd?#&=+%"  # raw; the URL carries it percent-encoded
OWNER_PASSWORD_URL = "P%40ss%3Aw%2Frd%3F%23%26%3D%2B%25"
LIMITED = "rt_nobypass"
LIMITED_PASSWORD = "limitedpw"
DIRECT_HOST = "ep-test-123456.eu-central-1.aws.neon.tech"
POOLER_HOST = "ep-test-123456-pooler.eu-central-1.aws.neon.tech"


def _docker(*args: str, check: bool = True, input: str | None = None, timeout: int = 180):
    done = subprocess.run(["docker", *args], capture_output=True, text=True, input=input, timeout=timeout)
    if check and done.returncode != 0:
        raise AssertionError(f"docker {' '.join(args[:3])} failed: {done.stderr}")
    return done


@pytest.fixture(scope="module")
def pg():
    tag = uuid.uuid4().hex[:8]
    network = f"portfyl-bkptest-net-{tag}"
    server = f"portfyl-bkptest-pg-{tag}"
    _docker("network", "create", network)
    try:
        _docker(
            "run", "-d", "--name", server, "--network", network,
            "--network-alias", DIRECT_HOST, "-e", "POSTGRES_PASSWORD=rootpw", PG_IMAGE,
        )
        for _ in range(60):
            if _docker("exec", server, "pg_isready", "-U", "postgres", check=False).returncode == 0:
                # the entrypoint restarts the server once after init; wait for the second start
                time.sleep(2)
                if _docker("exec", server, "pg_isready", "-U", "postgres", check=False).returncode == 0:
                    break
            time.sleep(1)
        else:
            raise AssertionError("throwaway postgres did not become ready")

        def sql(db: str, text: str, user: str = "postgres"):
            _docker("exec", "-i", server, "psql", "-U", user, "-d", db, "-v", "ON_ERROR_STOP=1", "-q", input=text)

        sql(
            "postgres",
            f"""
            CREATE ROLE {OWNER} LOGIN BYPASSRLS PASSWORD '{OWNER_PASSWORD}';
            CREATE ROLE {LIMITED} LOGIN PASSWORD '{LIMITED_PASSWORD}';
            CREATE DATABASE portfyl_bkp OWNER {OWNER};
            CREATE DATABASE portfyl_noerasure OWNER {OWNER};
            CREATE DATABASE restored OWNER postgres;
            """,
        )
        sql(
            "portfyl_bkp",
            f"""
            CREATE TABLE alembic_version (version_num varchar(32) PRIMARY KEY);
            INSERT INTO alembic_version VALUES ('0037_test');
            CREATE TABLE erasure_records (id int PRIMARY KEY, workspace_id uuid NOT NULL, erased_at timestamptz NOT NULL);
            INSERT INTO erasure_records VALUES (1, gen_random_uuid(), now()), (2, gen_random_uuid(), now());
            CREATE TABLE secret_rows (id int PRIMARY KEY, tenant text NOT NULL, body text);
            INSERT INTO secret_rows SELECT g, 't' || (g % 3), 'row ' || g FROM generate_series(1, 50) g;
            ALTER TABLE secret_rows ENABLE ROW LEVEL SECURITY;
            ALTER TABLE secret_rows FORCE ROW LEVEL SECURITY;
            CREATE POLICY tenant_only ON secret_rows USING (tenant = current_setting('app.tenant', true));
            GRANT SELECT ON ALL TABLES IN SCHEMA public TO {LIMITED};
            """,
            user=OWNER,
        )
        sql(
            "portfyl_noerasure",
            "CREATE TABLE alembic_version (version_num varchar(32)); INSERT INTO alembic_version VALUES ('x');",
            user=OWNER,
        )
        yield {"network": network, "server": server, "sql": sql}
    finally:
        subprocess.run(["docker", "rm", "-f", server], capture_output=True)
        subprocess.run(["docker", "network", "rm", network], capture_output=True)


def _url(db: str = "portfyl_bkp", host: str = DIRECT_HOST, user: str = OWNER, password: str = OWNER_PASSWORD_URL,
         scheme: str = "postgresql+psycopg", query: str = "sslmode=disable") -> str:
    return f"{scheme}://{user}:{password}@{host}:5432/{db}?{query}"


def _run_backup(pg, url: str, backup_dir: Path, *, image: str = PG_IMAGE, extra_env: dict | None = None,
                read_only: bool = False, mount: bool = True):
    b64 = base64.b64encode(SCRIPT.read_bytes()).decode("ascii")
    env = {"DATABASE_URL": url, "BACKUP_DIR": "/backup", "PORTFYL_BACKUP_SCRIPT_B64": b64, **(extra_env or {})}
    args = ["run", "--rm", "--network", pg["network"], "--entrypoint", "sh"]
    for key, value in env.items():
        args += ["-e", f"{key}={value}"]
    if mount:
        args += ["-v", f"{backup_dir}:/backup" + (":ro" if read_only else "")]
    args += [image, "-c", JOB_SHELL_COMMAND]
    return _docker(*args, check=False)


def _dumps(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.iterdir())


def _assert_no_secret(done) -> None:
    out = done.stdout + done.stderr
    for secret in (OWNER_PASSWORD, OWNER_PASSWORD_URL, LIMITED_PASSWORD, "rootpw"):
        assert secret not in out


@needs_docker
class TestInDocker:
    def test_success_publishes_a_valid_dump_and_it_restores_to_the_same_rows(self, pg, tmp_path):
        done = _run_backup(pg, _url(scheme="postgresql+psycopg", query="sslmode=disable&channel_binding=prefer&unknown=1"), tmp_path)
        assert done.returncode == 0, done.stderr
        _assert_no_secret(done)
        summary = json.loads(done.stdout.strip().splitlines()[-1])
        assert summary["status"] == "ok"
        assert re.fullmatch(r"portfyl-\d{8}T\d{6}Z\.dump", summary["file"])
        assert summary["server_major"] == 18 and summary["bytes"] > 0
        assert "ignored URL parameters: unknown" in done.stderr
        assert _dumps(tmp_path) == [summary["file"]]  # no .partial left behind

        # Restore into a second database as the postgres user and compare the rows.
        restore = _docker(
            "run", "--rm", "--network", pg["network"], "-v", f"{tmp_path}:/backup", "-e", "PGPASSWORD=rootpw",
            PG_IMAGE, "pg_restore", "-h", DIRECT_HOST, "-U", "postgres", "-d", "restored", "--no-owner",
            f"/backup/{summary['file']}", check=False,
        )
        assert restore.returncode == 0, restore.stderr
        query = (
            "SELECT (SELECT count(*) FROM secret_rows), (SELECT count(*) FROM erasure_records), "
            "(SELECT version_num FROM alembic_version), (SELECT md5(string_agg(body, ',' ORDER BY id)) FROM secret_rows)"
        )
        results = []
        for db in ("portfyl_bkp", "restored"):
            out = _docker("exec", pg["server"], "psql", "-U", "postgres", "-d", db, "-At", "-c", query).stdout.strip()
            results.append(out)
        assert results[0] == results[1] and results[0].startswith("50|2|0037_test|")
        policies = _docker("exec", pg["server"], "psql", "-U", "postgres", "-d", "restored", "-At", "-c",
                           "SELECT relforcerowsecurity FROM pg_class WHERE relname='secret_rows'").stdout.strip()
        assert policies == "t"

    def test_pooler_host_is_rewritten_to_the_direct_endpoint(self, pg, tmp_path):
        # The pooler name does not resolve in this network; only the direct one does.
        done = _run_backup(pg, _url(host=POOLER_HOST, scheme="postgresql"), tmp_path)
        assert done.returncode == 0, done.stderr
        _assert_no_secret(done)
        assert len(_dumps(tmp_path)) == 1

    def test_role_without_bypassrls_fails_and_leaves_no_file(self, pg, tmp_path):
        done = _run_backup(pg, _url(user=LIMITED, password=LIMITED_PASSWORD), tmp_path)
        assert done.returncode != 0
        assert "BYPASSRLS" in done.stderr
        assert _dumps(tmp_path) == []
        _assert_no_secret(done)

    def test_plain_pg_dump_also_fails_under_forced_rls_for_that_role(self, pg):
        done = _docker(
            "run", "--rm", "--network", pg["network"], "-e", f"PGPASSWORD={LIMITED_PASSWORD}", PG_IMAGE,
            "pg_dump", "-h", DIRECT_HOST, "-U", LIMITED, "-d", "portfyl_bkp", "--format=custom", "--file=/tmp/x.dump",
            check=False,
        )
        assert done.returncode != 0
        assert "row-level security" in done.stderr.lower() or "row security" in done.stderr.lower()

    def test_missing_erasure_records_fails_and_leaves_no_file(self, pg, tmp_path):
        done = _run_backup(pg, _url(db="portfyl_noerasure"), tmp_path)
        assert done.returncode != 0
        assert "erasure_records" in done.stderr
        assert _dumps(tmp_path) == []

    def test_old_pg_dump_than_server_is_refused_clearly(self, pg, tmp_path):
        _docker("pull", OLD_IMAGE, timeout=300)
        done = _run_backup(pg, _url(), tmp_path, image=OLD_IMAGE)
        assert done.returncode != 0
        assert "older than the PostgreSQL 18 server" in done.stderr
        assert _dumps(tmp_path) == []

    def test_wrong_password_fails_without_leaking_it(self, pg, tmp_path):
        done = _run_backup(pg, _url(password="wrongpw"), tmp_path)
        assert done.returncode != 0
        assert "wrongpw" not in done.stdout + done.stderr
        assert _dumps(tmp_path) == []

    def test_unmounted_or_read_only_bucket_fails(self, pg, tmp_path):
        done = _run_backup(pg, _url(), tmp_path, mount=False)
        assert done.returncode != 0 and "not a writable directory" in done.stderr
        done = _run_backup(pg, _url(), tmp_path, read_only=True)
        assert done.returncode != 0 and "offsite_backup_failed" in done.stderr
        assert _dumps(tmp_path) == []

    def test_prune_removes_only_our_expired_files(self, pg, tmp_path):
        now = datetime.now(timezone.utc)

        def name(age: timedelta, suffix: str = ".dump") -> str:
            return "portfyl-" + (now - age).strftime("%Y%m%dT%H%M%SZ") + suffix

        expired = [name(timedelta(days=6)), name(timedelta(days=30)), name(timedelta(days=8), ".dump.partial")]
        kept = [name(timedelta(days=5)), name(timedelta(hours=1)), "notes.txt", "portfyl-latest.dump"]
        for filename in expired + kept:
            (tmp_path / filename).write_bytes(b"x")
        done = _run_backup(pg, _url(), tmp_path)
        assert done.returncode == 0, done.stderr
        summary = json.loads(done.stdout.strip().splitlines()[-1])
        assert summary["pruned"] == 3
        remaining = _dumps(tmp_path)
        for filename in expired:
            assert filename not in remaining
        for filename in kept:
            assert filename in remaining
        assert summary["file"] in remaining
