# Off-site database backup (daily pg_dump to Cloud Storage)

Status: **prepared, not active.** Nothing in this document exists in the cloud
until the owner runs `deploy/setup-offsite-backup.ps1` (see "Set up"). Pre-launch
check: CHECK.md item 7.11. Roadmap item 39
(`docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md`).

## Why

The only backup of the Neon database is Neon's point-in-time restore (6 hours on
the Free plan, see [Neon PITR restore drill](neon-backup-restore.md)). A data
mistake found later than that, or the loss of the whole Neon project, cannot be
undone. This job keeps one `pg_dump` per day in a private bucket for a few days.

## What it is

- A **Cloud Run Job** `portfyl-offsite-backup` on the official
  `postgres:<major>-alpine` image (default major 18, no custom build), with the
  bucket mounted as a volume at `/backup`.
- It runs `deploy/backup/offsite-backup.sh` (POSIX sh). The setup script passes
  the file as base64 in the env var `PORTFYL_BACKUP_SCRIPT_B64`, written to a
  YAML file for `--env-vars-file`, so no comma or quote ever crosses the
  Windows/gcloud command line. The job command is
  `sh -c 'echo $PORTFYL_BACKUP_SCRIPT_B64 | base64 -d > /tmp/portfyl-backup.sh && sh /tmp/portfyl-backup.sh'`.
- **Cloud Scheduler** `portfyl-offsite-backup` starts it daily at **04:05 UTC**
  (next to the other hourly/daily jobs, so Neon is not woken for it alone).
- Identity: a new service account `portfyl-backup` with exactly two grants:
  `secretmanager.secretAccessor` on the one secret
  `portfyl-migration-database-url`, and `storage.objectUser` on the one bucket.
  The existing `portfyl-scheduler` account gets `run.invoker` on this one job.
  No project-wide role is granted.
- The database role is the **migration owner** (`neondb_owner`). It needs
  `BYPASSRLS`: with forced row-level security every other role would see no
  rows, and `pg_dump` fails loudly ("query would be affected by row-level
  security policy"). The script checks the role first and stops with a clear
  message. Keep it that way; never point this job at `portfyl_runtime`.

## What one run does

1. Prune: delete our own `portfyl-*.dump` and stale `.partial` files older than
   132 hours (5.5 days). This runs first, so expiry does not depend on today's
   dump succeeding.
2. Split `DATABASE_URL` (injected from Secret Manager) into `PG*` variables and
   unset it. `postgresql+psycopg://` becomes `postgresql://`, a `-pooler` host
   suffix is dropped (`pg_dump` needs the direct Neon endpoint), `sslmode`
   defaults to `require`. The URL is never printed and never put in a command
   line.
3. Check that `pg_dump` is at least the server's major version (else stop with
   "redeploy with image postgres:N-alpine") and that the role bypasses RLS.
4. `pg_dump --format=custom` into the container's temp storage.
5. Validate: `pg_restore --list` must read it, and its table of contents must
   contain the **data of `erasure_records` and `alembic_version`**.
6. Copy to `portfyl-YYYYMMDDTHHMMSSZ.dump.partial` in the bucket, compare it
   byte by byte with the local file, then rename to the final name. A partial
   file therefore never has a name that looks like a good backup.
7. Print one JSON line (`file`, `bytes`, `server_major`, `pruned`). Any failure
   prints `offsite_backup_failed: <reason>` on stderr (Cloud Logging severity
   ERROR) and exits non-zero. The bucket is left without a new file.

Memory note: Cloud Run's file system is in memory, so the dump counts against the
job's 1 GiB. Today's database is a few MB. Raise `--memory` in the setup script
well before the compressed dump nears 500 MB.

## Retention is a legal promise

The privacy policy (article 6) and the account-deletion dialog promise that erased
data disappears from backups **within 7 days**. Everything below serves that.

- **Self-pruning, 5.5 days.** Each run deletes dumps older than 132 hours. With a
  daily run a dump is therefore deleted at an age of about 6 days (never more than
  5.5 days + 24 hours + scheduling jitter, which is under 7 days).
- **Lifecycle rule, age 6 days, as a backstop.** GCS lifecycle actions are
  asynchronous; Google documents that they can lag (changes can take up to 24
  hours to apply, large buckets 24 to 72 hours). That is why the rule is 6 days
  and not 7, and why the job also deletes by itself.
- **Soft delete is switched OFF** (`--soft-delete-duration=0`). By default a
  deleted object (including one removed by lifecycle) stays restorable for 7 more
  days, which would make the real life of a dump up to 13 days and break the
  promise. A change of the soft delete duration only affects objects deleted
  afterwards.
- **Object versioning off, no bucket retention policy, no retention lock.** Any
  of these would keep or block data. The setup script reads the settings back
  after creating the bucket and **refuses to create the job or the schedule** if
  any of them is wrong.
- Downloaded dumps (restore drills) are copies outside this control. Delete them
  after the drill.

The newest dump is at most about 1 day old and the oldest about 6 days old, so
you have six restore points.

## Set up (owner, one command)

Prerequisites: `gcloud` logged in as an owner of the project; the secret
`portfyl-migration-database-url` holds the direct `neondb_owner` URL (it does, see
`deploy/cloudrun.md` section 4); the Neon project does not restrict inbound IPs
(Cloud Run Jobs have no fixed address).

```powershell
.\deploy\setup-offsite-backup.ps1 -ProjectId portfyl-prod-f6shqb
```

Look first, without changing anything (this does not even call gcloud):

```powershell
.\deploy\setup-offsite-backup.ps1 -ProjectId portfyl-prod-f6shqb -WhatIf
```

The script is idempotent. It enables the APIs, creates the service account and the
bucket `<project>-portfyl-offsite-backup` (EU region = the job region, uniform
bucket-level access, public access prevention enforced, soft delete off),
applies the lifecycle rule, verifies it, grants the two minimal roles, deploys the
job, runs it **once and waits**, checks that a dump file exists, and only then
creates the scheduler trigger. The first failing gcloud call stops it.
Parameters: `-Region`, `-BucketName`, `-BucketLocation`, `-BucketProjectId`
(put the bucket in a separate project so losing the production project does not
lose the dumps), `-DatabaseUrlSecret`, `-Schedule`, `-PostgresMajor`, `-Image`
(for example an Artifact Registry remote repository for Docker Hub, which Google
recommends for availability), `-LifecycleAgeDays`.

## Alerting: what it catches and what it does not

`deploy/monitoring-policies.json` has the policy **Portfyl off-site backup
failed**: any ERROR-or-higher log line of the Cloud Run job. That covers a script
failure (every failure path prints `offsite_backup_failed`), a non-zero exit and,
as far as Cloud Run logs them as errors, a container that cannot start (for
example the image cannot be pulled or the bucket cannot be mounted). Apply it like
the other policies (see [Scheduler and monitoring operations](scheduler-monitoring.md)):
substitute the notification channel for `__NOTIFICATION_CHANNEL__` and submit it
to Cloud Monitoring. A defined policy is not an applied one.

Not caught:

- The trigger never fires (scheduler job paused or deleted, job deleted). A failing
  trigger call (for example a lost `run.invoker` grant) is caught by the existing
  "Portfyl scheduler execution error" policy, because the trigger is named
  `portfyl-offsite-backup`; a silently paused or deleted trigger is not.
- A run that finishes but whose dump is too small or odd. The script only checks
  that the dump is readable and contains the two tables.
- There is no success heartbeat in `/health` (the job does not talk to the app).

So once a week look at the newest file (below) until a success-absence alert exists.

## Check that it works

```powershell
gcloud storage ls --long gs://portfyl-prod-f6shqb-portfyl-offsite-backup
gcloud run jobs executions list --job=portfyl-offsite-backup --region=europe-west1 --project=portfyl-prod-f6shqb
gcloud scheduler jobs describe portfyl-offsite-backup --location=europe-west1 --project=portfyl-prod-f6shqb
```

Expect one file per day, none older than 6 days, the newest from today (the
scheduler runs at 04:05 UTC). To run it now: `gcloud run jobs execute portfyl-offsite-backup --region=europe-west1 --project=portfyl-prod-f6shqb --wait`.
Settings: `gcloud storage buckets describe gs://BUCKET --raw` must show
`softDeletePolicy.retentionDurationSeconds` `0`, one `Delete` lifecycle rule with
`age` 6, `publicAccessPrevention` `enforced`, no `retentionPolicy`.

## Restore into a disposable database

Never restore over production. Use a throwaway PostgreSQL of the same or a newer
major version (here: Docker Desktop, an unused port, unique name):

```powershell
gcloud storage cp gs://BUCKET/portfyl-20261219T040500Z.dump .
docker run -d --name portfyl-restore-drill -e POSTGRES_PASSWORD=restore -p 55461:5432 postgres:18
docker exec portfyl-restore-drill psql -U postgres -c "CREATE ROLE portfyl_runtime NOLOGIN" -c "CREATE DATABASE restored"
docker cp portfyl-20261219T040500Z.dump portfyl-restore-drill:/tmp/restore.dump
docker exec portfyl-restore-drill pg_restore -U postgres -d restored --no-owner /tmp/restore.dump
```

`portfyl_runtime` must exist before the restore because the grants and policies
refer to it (on Neon it exists cluster-wide). Expect a few messages about
Neon-internal roles or extensions; they are not data errors, but record them in the
drill record. This has been tested against a synthetic database (rows and forced
RLS came back identical), not yet against the real Neon dump: do that drill once
(CHECK.md 7.11).

Then follow [the Neon restore drill](neon-backup-restore.md) from the validation
stage, with the restored database as the target:

```powershell
$env:RESTORE_DATABASE_URL = "postgresql://postgres:restore@localhost:55461/restored"
python deploy/validate-restore.py --database-url-env RESTORE_DATABASE_URL --capture --output docs/operations/control-files/restore-self.json
python deploy/validate-restore.py --database-url-env RESTORE_DATABASE_URL --control-file docs/operations/control-files/restore-self.json
```

The self-captured control file checks Alembic head, forced RLS with policies and
the runtime role, but its table counts compare the database with itself. Compare the
counts with a fresh `--capture` of production by eye (they differ by up to a day of
changes).

Finally repeat the erasures made after the dump. The time of the dump is in the
file name (UTC):

```powershell
$env:OLD_PROD_URL = "<live production, owner role>"
python deploy/reapply-erasures.py --source-url-env OLD_PROD_URL --target-url-env RESTORE_DATABASE_URL --since 2026-12-19T04:05:00+00:00
python deploy/reapply-erasures.py --source-url-env OLD_PROD_URL --target-url-env RESTORE_DATABASE_URL --since 2026-12-19T04:05:00+00:00 --apply
```

Do the dry run first; the script subtracts a one-hour safety margin itself.

### Limitation: if the whole Neon project is lost

`reapply-erasures.py` reads `erasure_records` from the **live** database. If Neon
is gone, the only copy of that table is inside the dump, so it lists erasures only
up to the moment of the dump. Accounts erased **after** the newest dump (up to about
a day) are not in any `erasure_records` and would come back after a restore. Before
the restored service sees users, the operator must close that gap by other means:

1. Find the erasures the dump does not know about, from systems that keep their
   own record: a user in the restored database whose Firebase identity no longer
   exists in Firebase Authentication was erased after the dump (erasure deletes the
   Firebase identity together with the last workspace); a Stripe customer that was
   deleted (`deleted: true`); the "account deleted" notice e-mails sent through
   Brevo. Cloud Logging keeps `workspace deleted immediately` lines for 30 days,
   but they carry no ids: they only tell you how many deletions there were and
   when.
2. Erase each such workspace and user again, by UUID, through the normal deletion
   path, and add a row for each to `erasure_records` in the restored database so
   that the next restore knows about it.
3. Only then switch traffic. Write the list and the time in the incident record.

If you must restore an **older** dump (the newest one is damaged) and Neon is
lost, restore the newest readable dump into a scratch database as well and use it
as `--source-url-env`: its `erasure_records` lists the erasures up to its own time,
which the older dump does not know.

There is no automatic way to close this gap. It is a known, accepted limit of a
daily dump; a shorter interval or Neon PITR on a paid plan narrows it.

## Cost and risks

Cloud Run job time is about a minute a day; six small dumps in a regional bucket
cost cents. Risks to watch: the image tag `postgres:N-alpine` is pulled from Docker
Hub at each run (cached up to an hour; use an Artifact Registry remote repository
if Docker Hub availability matters); when Neon moves to a newer PostgreSQL major
version, the job fails with a clear message until `-PostgresMajor` is raised and
the setup script is run again; a role change that removes `BYPASSRLS` from the
migration owner fails the job instead of producing an incomplete dump.

## Tests

`backend/tests/test_offsite_backup.py`: static checks of the script, the setup
script and the policy, URL parsing with a local `sh`, and, with
`PORTFYL_BACKUP_DOCKER_TESTS=1` and Docker running, the real script in
`postgres:18-alpine` against a throwaway PostgreSQL container (success, restore to
the same rows, pooler rewrite, special characters in the password, role without
`BYPASSRLS`, missing `erasure_records`, older `pg_dump`, wrong password, unmounted
and read-only bucket, pruning, no secret in the output). It creates and removes
only its own uniquely named network and container.

## Related

- Hubs: [[Deploy and operations]] · [[Account deletion and data lifecycle]] · [[Database and migrations]]
- Docs: [[operations/neon-backup-restore]] · [[operations/scheduler-monitoring]] · [[compliance/data-processing-inventory]]
- Code: [[deploy.setup-offsite-backup (ps1)]] · [[deploy.reapply-erasures (py)]] · [[deploy.validate-restore (py)]] · [[deploy.monitoring-policies (json)]]
