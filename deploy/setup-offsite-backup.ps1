[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectId,

    # Region of the Cloud Run Job and of Cloud Scheduler (production service: europe-west1).
    [string]$Region = "europe-west1",

    # Bucket for the dumps. Default: <project>-portfyl-offsite-backup.
    [string]$BucketName = "",

    # Project that owns the bucket. Default: the same project. A different project
    # protects the dumps if the production project is lost.
    [string]$BucketProjectId = "",

    # EU location of the bucket. Default: the job region (an EU region).
    [string]$BucketLocation = "",

    # Secret holding the migration-owner (neondb_owner, direct) URL. It needs BYPASSRLS.
    [string]$DatabaseUrlSecret = "portfyl-migration-database-url",

    [string]$JobName = "portfyl-offsite-backup",

    # New service account for the job (secret + bucket access only).
    [string]$BackupServiceAccountName = "portfyl-backup",

    # Existing Cloud Scheduler caller (deploy/cloudrun.md section 9); gets run.invoker on this one job.
    [string]$SchedulerServiceAccountName = "portfyl-scheduler",

    # Daily, near the existing hourly jobs so Neon is not woken separately.
    [string]$Schedule = "5 4 * * *",

    # Must be >= the Neon server major version (PostgreSQL 18 verified 2026-09-09).
    [int]$PostgresMajor = 18,

    # Empty = docker.io/library/postgres:<major>-alpine. An Artifact Registry remote repository works too.
    [string]$Image = "",

    # Lifecycle backstop. The job also deletes its own dumps older than 5.5 days.
    [int]$LifecycleAgeDays = 6
)

# Prepares the daily off-site pg_dump of Neon into a private Cloud Storage bucket:
#   service account + bucket (EU, uniform access, public access prevention, soft delete OFF,
#   lifecycle delete after 6 days) + Cloud Run Job + one manual run + Cloud Scheduler trigger.
# Idempotent: run it again to converge. -WhatIf prints every command and runs nothing
# (it does not even call gcloud). The first failing gcloud call stops the script.
# Background and the retention reasoning: docs/operations/offsite-backup.md.

$ErrorActionPreference = 'Stop'

if ($BucketProjectId -eq "") { $BucketProjectId = $ProjectId }
if ($BucketName -eq "") { $BucketName = "$ProjectId-portfyl-offsite-backup" }
if ($BucketLocation -eq "") { $BucketLocation = $Region }
if ($Image -eq "") { $Image = "docker.io/library/postgres:$PostgresMajor-alpine" }

$BackupSa = "$BackupServiceAccountName@$ProjectId.iam.gserviceaccount.com"
$SchedulerSa = "$SchedulerServiceAccountName@$ProjectId.iam.gserviceaccount.com"
$SchedulerJobName = $JobName
$MountPath = "/backup"
# Same string as in docs/operations/offsite-backup.md and backend/tests/test_offsite_backup.py.
$JobShellCommand = 'echo $PORTFYL_BACKUP_SCRIPT_B64 | base64 -d > /tmp/portfyl-backup.sh && sh /tmp/portfyl-backup.sh'

$script:DryRun = [bool]$WhatIfPreference
$script:Step = 0

function Write-Plan([string]$Text) {
    Write-Host $Text
}

# Runs gcloud for a change. With -WhatIf only prints it. Stops the script when gcloud fails.
function Invoke-GcloudChange {
    param([string]$Description, [string[]]$GcloudArgs, [int]$Retries = 0)
    $script:Step++
    Write-Plan ("[{0}] {1}" -f $script:Step, $Description)
    Write-Plan ("      gcloud " + ($GcloudArgs -join " "))
    if ($script:DryRun) { return }
    if (-not $PSCmdlet.ShouldProcess($Description)) { return }
    $attempt = 0
    while ($true) {
        $attempt++
        & gcloud @GcloudArgs
        if ($LASTEXITCODE -eq 0) { return }
        if ($attempt -gt $Retries) {
            throw "gcloud failed (exit code $LASTEXITCODE) in step: $Description"
        }
        Write-Host "      not ready yet (new resources need a few seconds to propagate); retrying in 10 s..."
        Start-Sleep -Seconds 10
    }
}

# Read-only gcloud call. Returns @{ Ok = <exit code 0>; Out = <stdout lines> }; stderr is hidden
# because "not found" is an expected answer for the existence checks.
function Invoke-GcloudRead {
    param([string[]]$GcloudArgs)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = & gcloud @GcloudArgs 2>$null
        return [pscustomobject]@{ Ok = ($LASTEXITCODE -eq 0); Out = @($out) }
    }
    finally {
        $ErrorActionPreference = $previous
    }
}

function Test-GcloudExists([string[]]$GcloudArgs) {
    if ($script:DryRun) { return $false }
    return (Invoke-GcloudRead $GcloudArgs).Ok
}

# ---- local preparation (no cloud access) -------------------------------------------------------

$scriptFile = Join-Path $PSScriptRoot "backup\offsite-backup.sh"
if (-not (Test-Path $scriptFile)) { throw "Missing $scriptFile" }
$scriptText = [System.IO.File]::ReadAllText($scriptFile).Replace("`r`n", "`n")
$scriptB64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($scriptText))
if ($scriptB64.Length -gt 30000) { throw "Backup script is too large for an environment variable ($($scriptB64.Length) characters)." }

$tempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("portfyl-offsite-backup-" + [guid]::NewGuid().ToString("N"))
$lifecycleFile = Join-Path $tempDir "lifecycle.json"
$envFile = Join-Path $tempDir "env.yaml"
$lifecycleJson = '{"rule":[{"action":{"type":"Delete"},"condition":{"age":' + $LifecycleAgeDays + '}}]}'
$envYaml = "BACKUP_DIR: `"$MountPath`"`nPORTFYL_BACKUP_SCRIPT_B64: `"$scriptB64`"`n"

Write-Plan "Off-site backup setup"
Write-Plan "  project=$ProjectId region=$Region bucket=gs://$BucketName (project $BucketProjectId, location $BucketLocation)"
Write-Plan "  job=$JobName image=$Image secret=$DatabaseUrlSecret schedule='$Schedule' (UTC)"
Write-Plan "  job service account=$BackupSa  scheduler caller=$SchedulerSa"
if ($script:DryRun) { Write-Plan "  -WhatIf: nothing below is executed, gcloud is not called at all." }
Write-Plan ""

try {
    if (-not $script:DryRun) {
        New-Item -ItemType Directory -Force -Path $tempDir | Out-Null
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($lifecycleFile, $lifecycleJson, $utf8NoBom)
        [System.IO.File]::WriteAllText($envFile, $envYaml, $utf8NoBom)
    }

    # ---- 1. APIs and the job's service account ---------------------------------------------------

    Invoke-GcloudChange "Enable the APIs this setup uses (no-op when already on)" @(
        "services", "enable", "run.googleapis.com", "cloudscheduler.googleapis.com",
        "secretmanager.googleapis.com", "storage.googleapis.com", "--project=$ProjectId")

    if (-not (Test-GcloudExists @("iam", "service-accounts", "describe", $BackupSa, "--project=$ProjectId", "--format=value(email)"))) {
        Invoke-GcloudChange "Create the job's service account" @(
            "iam", "service-accounts", "create", $BackupServiceAccountName,
            "--display-name=Portfyl off-site backup job", "--project=$ProjectId")
    }
    else {
        Write-Plan "Service account $BackupSa already exists."
    }

    # ---- 2. Bucket ---------------------------------------------------------------------------------

    $bucketExists = Test-GcloudExists @("storage", "buckets", "describe", "gs://$BucketName", "--project=$BucketProjectId", "--format=value(name)")
    if (-not $bucketExists) {
        Invoke-GcloudChange "Create the private EU bucket (soft delete OFF, uniform access, public access prevention)" @(
            "storage", "buckets", "create", "gs://$BucketName", "--project=$BucketProjectId",
            "--location=$BucketLocation", "--uniform-bucket-level-access", "--public-access-prevention",
            "--soft-delete-duration=0")
    }
    Invoke-GcloudChange "Enforce lifecycle (delete after $LifecycleAgeDays days), soft delete OFF, no versioning on the bucket" @(
        "storage", "buckets", "update", "gs://$BucketName", "--project=$BucketProjectId",
        "--uniform-bucket-level-access", "--public-access-prevention", "--no-versioning",
        "--soft-delete-duration=0", "--lifecycle-file=$lifecycleFile")

    # ---- 3. Verify the retention settings; refuse to go on when wrong -------------------------------

    if (-not $script:DryRun) {
        $raw = Invoke-GcloudRead @("storage", "buckets", "describe", "gs://$BucketName", "--project=$BucketProjectId", "--raw", "--format=json")
        if (-not $raw.Ok) { throw "Cannot read the bucket settings back; not scheduling anything." }
        $bucket = ($raw.Out -join "`n") | ConvertFrom-Json
        $problems = @()

        $rules = @()
        if ($bucket.lifecycle -and $bucket.lifecycle.rule) { $rules = @($bucket.lifecycle.rule) }
        $deleteRules = @($rules | Where-Object { $_.action.type -eq "Delete" -and $null -ne $_.condition.age -and [int]$_.condition.age -le $LifecycleAgeDays })
        if ($rules.Count -ne 1 -or $deleteRules.Count -ne 1) {
            $problems += "lifecycle must be exactly one Delete rule with age <= $LifecycleAgeDays days (found $($rules.Count) rule(s))"
        }
        if ($null -eq $bucket.softDeletePolicy -or $null -eq $bucket.softDeletePolicy.retentionDurationSeconds -or [int64]$bucket.softDeletePolicy.retentionDurationSeconds -ne 0) {
            $problems += "soft delete must be disabled (retentionDurationSeconds 0); it would keep erased data 7 more days"
        }
        if ($bucket.versioning -and $bucket.versioning.enabled) { $problems += "object versioning must be off" }
        if ($bucket.retentionPolicy) { $problems += "a bucket retention policy must not exist (it would block deletion)" }
        if (-not ($bucket.iamConfiguration -and $bucket.iamConfiguration.publicAccessPrevention -eq "enforced")) { $problems += "public access prevention must be enforced" }
        if (-not ($bucket.iamConfiguration -and $bucket.iamConfiguration.uniformBucketLevelAccess -and $bucket.iamConfiguration.uniformBucketLevelAccess.enabled)) { $problems += "uniform bucket-level access must be on" }
        if ("$($bucket.location)" -notmatch '^(?i)(EU|EUROPE-)') { $problems += "bucket location must be in the EU (found '$($bucket.location)')" }

        if ($problems.Count -gt 0) {
            Write-Host "Bucket gs://$BucketName has the wrong settings:"
            $problems | ForEach-Object { Write-Host "  - $_" }
            throw "Refusing to create the job or the schedule: the 7-day erasure promise would not hold. Fix the bucket, or inspect it with: gcloud storage buckets describe gs://$BucketName --raw"
        }
        Write-Plan "Bucket settings verified: Delete after <= $LifecycleAgeDays days, soft delete off, no versioning, no retention lock, public access prevented, EU."
    }
    else {
        Write-Plan "(After the bucket step the real run reads the settings back and refuses to go on when lifecycle, soft delete, versioning, retention lock, public access prevention or EU location are wrong.)"
    }

    # ---- 4. Least-privilege access --------------------------------------------------------------------

    Invoke-GcloudChange "Let the job read/write/delete objects in this one bucket only" @(
        "storage", "buckets", "add-iam-policy-binding", "gs://$BucketName", "--project=$BucketProjectId",
        "--member=serviceAccount:$BackupSa", "--role=roles/storage.objectUser") -Retries 6

    Invoke-GcloudChange "Let the job read this one secret only" @(
        "secrets", "add-iam-policy-binding", $DatabaseUrlSecret, "--project=$ProjectId",
        "--member=serviceAccount:$BackupSa", "--role=roles/secretmanager.secretAccessor") -Retries 6

    # ---- 5. The Cloud Run Job ---------------------------------------------------------------------------

    # The script travels as base64 in a YAML env file (no comma/quote problems on Windows).
    # --args keeps one comma-free value: "-c" and the command line below.
    Invoke-GcloudChange "Deploy the Cloud Run Job $JobName" @(
        "run", "jobs", "deploy", $JobName,
        "--project=$ProjectId", "--region=$Region", "--image=$Image",
        "--service-account=$BackupSa",
        "--set-secrets=DATABASE_URL=$($DatabaseUrlSecret):latest",
        "--env-vars-file=$envFile",
        "--add-volume=name=backup,type=cloud-storage,bucket=$BucketName",
        "--add-volume-mount=volume=backup,mount-path=$MountPath",
        "--command=sh",
        "--args=-c,$JobShellCommand",
        "--tasks=1", "--parallelism=1", "--max-retries=1", "--task-timeout=900s",
        "--cpu=1", "--memory=1Gi")

    Invoke-GcloudChange "Let the scheduler caller run this one job only" @(
        "run", "jobs", "add-iam-policy-binding", $JobName, "--project=$ProjectId", "--region=$Region",
        "--member=serviceAccount:$SchedulerSa", "--role=roles/run.invoker")

    # ---- 6. One manual run, and only then the schedule ------------------------------------------------------

    Invoke-GcloudChange "Run the job once now and wait for it (a failure stops the setup before scheduling)" @(
        "run", "jobs", "execute", $JobName, "--project=$ProjectId", "--region=$Region", "--wait")

    if (-not $script:DryRun) {
        $listing = Invoke-GcloudRead @("storage", "ls", "--project=$BucketProjectId", "gs://$BucketName/portfyl-*.dump")
        if (-not $listing.Ok -or $listing.Out.Count -lt 1) {
            throw "The manual run reported success but gs://$BucketName holds no portfyl-*.dump file; not scheduling."
        }
        Write-Plan "Dump files in the bucket:"
        $listing.Out | ForEach-Object { Write-Plan "  $_" }
    }

    $schedulerUri = "https://run.googleapis.com/v2/projects/$ProjectId/locations/$Region/jobs/${JobName}:run"
    $schedulerArgs = @(
        $SchedulerJobName, "--project=$ProjectId", "--location=$Region",
        "--schedule=$Schedule", "--time-zone=Etc/UTC", "--uri=$schedulerUri", "--http-method=POST",
        "--oauth-service-account-email=$SchedulerSa",
        "--attempt-deadline=180s", "--max-retry-attempts=2", "--min-backoff=30s", "--max-backoff=300s")
    if (Test-GcloudExists @("scheduler", "jobs", "describe", $SchedulerJobName, "--project=$ProjectId", "--location=$Region", "--format=value(name)")) {
        Invoke-GcloudChange "Update the Cloud Scheduler trigger" (@("scheduler", "jobs", "update", "http") + $schedulerArgs)
    }
    else {
        Invoke-GcloudChange "Create the Cloud Scheduler trigger (daily, UTC)" (@("scheduler", "jobs", "create", "http") + $schedulerArgs)
    }

    Write-Plan ""
    if ($script:DryRun) {
        Write-Plan "WhatIf finished. Nothing was created or changed."
    }
    else {
        Write-Plan "Done. First run succeeded; the trigger fires daily at '$Schedule' UTC."
        Write-Plan "Check: gcloud storage ls gs://$BucketName ; gcloud run jobs executions list --job=$JobName --region=$Region --project=$ProjectId"
    }
}
finally {
    if (Test-Path $tempDir) { Remove-Item -Recurse -Force $tempDir }
}
