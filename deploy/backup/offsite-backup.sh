#!/bin/sh
# Portfyl off-site database backup: one pg_dump of Neon into the mounted bucket.
# Runs inside the Cloud Run Job "portfyl-offsite-backup" (official
# postgres:<major>-alpine image, busybox sh). deploy/setup-offsite-backup.ps1
# passes this file in as base64 in PORTFYL_BACKUP_SCRIPT_B64. Design, retention
# reasoning and restore steps: docs/operations/offsite-backup.md.
#
# Input (environment):
#   DATABASE_URL   migration-owner URL from Secret Manager (needs BYPASSRLS).
#                  SQLAlchemy "postgresql+psycopg://" and Neon "-pooler" hosts
#                  are rewritten. Never printed, never put in process arguments:
#                  it is split into PG* variables and then unset.
#   BACKUP_DIR     the bucket mount (default /backup); must already exist.
#   BACKUP_PRUNE_AFTER_HOURS  delete our own dumps older than this (default
#                  132 = 5.5 days; see "Retention" in the doc).
# Output: one JSON line on stdout on success; on any failure a line starting
# "offsite_backup_failed:" on stderr and a non-zero exit.
set -eu
umask 077

BACKUP_DIR=${BACKUP_DIR:-/backup}
PRUNE_AFTER_HOURS=${BACKUP_PRUNE_AFTER_HOURS:-132}
WORK=
PARTIAL=

fail() {
  printf 'offsite_backup_failed: %s\n' "$*" >&2
  exit 1
}

cleanup() {
  [ -z "$PARTIAL" ] || rm -f "$PARTIAL"
  [ -z "$WORK" ] || rm -rf "$WORK"
}

# Percent-decoding of one URL component, read from stdin (so the value never
# appears in a process argument).
urldecode() {
  awk 'BEGIN { hex = "0123456789ABCDEF" }
  {
    s = $0; out = ""
    while (length(s) > 0) {
      c = substr(s, 1, 1)
      if (c == "%" && length(s) >= 3) {
        a = index(hex, toupper(substr(s, 2, 1))); b = index(hex, toupper(substr(s, 3, 1)))
        if (a > 0 && b > 0) { out = out sprintf("%c", (a - 1) * 16 + (b - 1)); s = substr(s, 4); continue }
      }
      out = out c; s = substr(s, 2)
    }
    printf "%s", out
  }'
}

dec() { printf '%s' "$1" | urldecode; }

# postgresql://user:pass@host:port/db?query  ->  PG* environment variables.
parse_database_url() {
  _url=$1
  case $_url in
    postgresql://*|postgres://*|postgresql+*://*) _rest=${_url#*://} ;;
    *) fail "DATABASE_URL has an unsupported scheme (expected postgresql://, postgres:// or postgresql+driver://)" ;;
  esac
  case $_rest in
    */*) _auth=${_rest%%/*}; _path=${_rest#*/} ;;
    *) fail "DATABASE_URL has no database name" ;;
  esac
  case $_auth in
    *@*) _userinfo=${_auth%@*}; _hostport=${_auth##*@} ;;
    *) fail "DATABASE_URL has no user" ;;
  esac
  case $_userinfo in
    *:*) _user=${_userinfo%%:*}; _pass=${_userinfo#*:} ;;
    *) _user=$_userinfo; _pass= ;;
  esac
  case $_hostport in
    \[*) fail "IPv6 literal hosts are not supported" ;;
    *:*) _host=${_hostport%%:*}; _port=${_hostport#*:} ;;
    *) _host=$_hostport; _port= ;;
  esac
  _db=${_path%%\?*}
  case $_path in *\?*) _query=${_path#*\?} ;; *) _query= ;; esac
  [ -n "$_user" ] && [ -n "$_host" ] && [ -n "$_db" ] || fail "DATABASE_URL is missing user, host or database"

  # pg_dump needs the direct endpoint: the PgBouncer pooler breaks it.
  PGHOST=$(printf '%s' "$_host" | sed 's/^\([^.]*\)-pooler\./\1./')
  PGPORT=${_port:-5432}
  PGUSER=$(dec "$_user")
  PGDATABASE=$(dec "$_db")
  export PGHOST PGPORT PGUSER PGDATABASE
  if [ -n "$_pass" ]; then PGPASSWORD=$(dec "$_pass"); export PGPASSWORD; fi

  PGSSLMODE=require
  PGCONNECT_TIMEOUT=30
  PGAPPNAME=portfyl-offsite-backup
  _ignored=
  set -f
  _oldifs=$IFS; IFS='&'
  # shellcheck disable=SC2086
  set -- $_query
  IFS=$_oldifs
  set +f
  for _pair in "$@"; do
    _k=${_pair%%=*}
    _v=$(dec "${_pair#*=}")
    case $_k in
      sslmode) PGSSLMODE=$_v ;;
      channel_binding) PGCHANNELBINDING=$_v; export PGCHANNELBINDING ;;
      connect_timeout) PGCONNECT_TIMEOUT=$_v ;;
      application_name) PGAPPNAME=$_v ;;
      options) PGOPTIONS=$_v; export PGOPTIONS ;;
      "") ;;
      *) _ignored="$_ignored $_k" ;;
    esac
  done
  export PGSSLMODE PGCONNECT_TIMEOUT PGAPPNAME PGPASSFILE=/dev/null
  [ -z "$_ignored" ] || printf 'offsite_backup: ignored URL parameters:%s\n' "$_ignored" >&2
}

# Delete our own dumps (and stale .partial files) older than the cutoff. The
# bucket lifecycle rule is only a backstop: it is asynchronous and can lag.
prune_old() {
  _cutoff=$(date -u -d "@$(( $(date -u +%s) - PRUNE_AFTER_HOURS * 3600 ))" +%Y%m%dT%H%M%SZ) || return 1
  _cutoff_n=$(printf '%s' "$_cutoff" | tr -d TZ)
  PRUNED=0
  _status=0
  for _f in "$BACKUP_DIR"/portfyl-*.dump "$BACKUP_DIR"/portfyl-*.dump.partial; do
    [ -e "$_f" ] || continue
    _stamp=${_f##*/portfyl-}; _stamp=${_stamp%%.*}
    case $_stamp in
      [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9]Z) ;;
      *) continue ;;
    esac
    _n=$(printf '%s' "$_stamp" | tr -d TZ)
    if [ "$_n" -lt "$_cutoff_n" ]; then
      rm -f "$_f" || true
      if [ -e "$_f" ]; then _status=1; else PRUNED=$((PRUNED + 1)); fi
    fi
  done
  return $_status
}

main() {
  [ -n "${DATABASE_URL:-}" ] || fail "DATABASE_URL is not set"
  case $PRUNE_AFTER_HOURS in ''|*[!0-9]*) fail "BACKUP_PRUNE_AFTER_HOURS must be a whole number" ;; esac
  [ -d "$BACKUP_DIR" ] && [ -w "$BACKUP_DIR" ] || fail "BACKUP_DIR $BACKUP_DIR is not a writable directory (bucket volume not mounted?)"

  parse_database_url "$DATABASE_URL"
  unset DATABASE_URL

  # Legal promise first: expired dumps go even if today's dump later fails.
  PRUNED=0
  PRUNE_FAILED=0
  prune_old || PRUNE_FAILED=1

  WORK=$(mktemp -d)
  trap cleanup EXIT
  trap 'exit 1' INT TERM

  # pg_dump must be at least as new as the server; refuse clearly otherwise.
  server_num=$(psql -w -X -At -c "SHOW server_version_num") || fail "cannot connect to the database (check the secret, the direct endpoint and Neon IP allow-list)"
  server_major=$((server_num / 10000))
  client_major=$(pg_dump --version | awk '{ split($NF, v, "."); print v[1] + 0 }')
  [ "$client_major" -ge "$server_major" ] || fail "pg_dump $client_major is older than the PostgreSQL $server_major server; redeploy the job with image postgres:$server_major-alpine (setup-offsite-backup.ps1 -PostgresMajor $server_major)"

  # Forced row-level security hides rows from every role without BYPASSRLS.
  bypass=$(psql -w -X -At -c "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user") || fail "role check failed"
  [ "$bypass" = "t" ] || fail "the database role has neither BYPASSRLS nor superuser, so the dump would miss rows under forced RLS; use the migration owner secret"

  stamp=$(date -u +%Y%m%dT%H%M%SZ)
  name="portfyl-$stamp.dump"
  final="$BACKUP_DIR/$name"
  [ ! -e "$final" ] || fail "$name already exists"

  dump="$WORK/$name"
  pg_dump -w --format=custom --file="$dump" || fail "pg_dump failed"
  [ -s "$dump" ] || fail "pg_dump produced an empty file"

  # A usable dump has a readable table of contents with the data of the two
  # tables a restore cannot do without.
  pg_restore --list "$dump" > "$WORK/toc.txt" || fail "pg_restore cannot read the dump"
  for table in alembic_version erasure_records; do
    grep -Eq " TABLE DATA [^ ]+ $table " "$WORK/toc.txt" || fail "the dump has no data entry for table $table"
  done

  # Copy under a .partial name, compare, then publish under the final name:
  # a half-written file never carries a name that looks like a good backup.
  PARTIAL="$final.partial"
  cp "$dump" "$PARTIAL" || fail "copy to the bucket failed"
  cmp -s "$dump" "$PARTIAL" || fail "the copy in the bucket differs from the dump"
  mv "$PARTIAL" "$final" || fail "could not publish $name"
  PARTIAL=
  bytes=$(wc -c < "$final" | tr -d ' ')

  [ "$PRUNE_FAILED" = 0 ] || fail "$name was written, but expired dumps could not be deleted (retention promise at risk)"
  printf '{"status":"ok","file":"%s","bytes":%s,"server_major":%s,"client_major":%s,"pruned":%s}\n' \
    "$name" "$bytes" "$server_major" "$client_major" "$PRUNED"
}

# Tests source this file for the functions above without running a backup.
if [ "${OFFSITE_BACKUP_SOURCE_ONLY:-}" = "1" ]; then
  return 0 2>/dev/null || exit 0
fi
main
