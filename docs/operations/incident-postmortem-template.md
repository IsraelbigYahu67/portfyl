# Incident post-mortem template

Copy this file to `docs/operations/postmortems/YYYY-MM-DD-<short-title>.md`
and fill in the blanks. It is blameless: describe what the system and the
process allowed, not who made a mistake. Keep it short; delete a line that does
not apply instead of writing "n/a" paragraphs.

Rules for the content (same as the
[incident playbook](security-incident-response.md)): no personal data, no raw
holdings or transaction rows, no tokens or connection strings, no e-mail
addresses. Use opaque IDs only (workspace `public_id`, Cloud Run revision,
Stripe subscription id, job name, correlation id).

## Metadata

| Field | Value |
| --- | --- |
| Incident ID | `INC-YYYY-MM-DD-N` |
| Severity | SEV-1 / SEV-2 / SEV-3 (definitions in the playbook, "Severity"); final level and highest level reached |
| Status | open / contained / resolved / post-mortem done |
| Detected (UTC) | |
| Declared (UTC) | |
| Contained (UTC) | |
| Resolved (UTC) | |
| Incident lead | |
| Deputy | |
| Post-mortem author / date | |
| Review meeting date | |

## Summary

Two or three sentences: what broke, for whom, for how long, how it was fixed.

## Impact

- **Users:** number of affected workspaces (count only) and what they could not
  do. Free / Investor / Pro split if relevant.
- **Data:** was personal data accessed, changed, lost or unavailable? yes / no /
  unknown, and how that was established (audit actions, counts, control totals).
  List affected workspaces by opaque ID only, if at all.
- **Money:** failed or duplicated charges, refunds, missed billing syncs, lost
  revenue, extra cloud cost. Amounts as totals, no customer names.
- **Duration of user impact (UTC start to end):**

## Timeline (UTC)

| Time (UTC) | Event | Source (log, alert, person) |
| --- | --- | --- |
| | First symptom or change that caused it | |
| | Detected | |
| | Incident declared, lead assigned | |
| | Contained | |
| | Fixed / recovered | |
| | Recovery gate passed (playbook, "Recovery gate") | |
| | Closed | |

## Detection

- How was it found (alert name, user report, test, audit)?
- Time from first symptom to detection:
- Was there an alert that should have fired but did not? Which gap in
  `deploy/monitoring-policies.json` or in `/health`?

## Root cause and contributing factors

Five whys (stop when you reach a process or design cause, not a person):

1. Why did the user-visible problem happen?
2. Why?
3. Why?
4. Why?
5. Why?

Contributing factors (missing test, missing alert, unclear runbook, unsafe
default, third-party behaviour):

-

## What went well / badly / luck

- **Went well:**
- **Went badly:**
- **Luck** (things that limited the damage by chance and cannot be relied on):

## Notification decision

Fill in even when the answer is "no notification". Decision owners are the
controller (founder) and qualified counsel; see "Notification assessment" and
"Notification deadlines (GDPR)" in [security-incident-response.md](security-incident-response.md).

| Question | Answer |
| --- | --- |
| Personal-data breach (Art. 4(12) GDPR) confirmed or credibly suspected? | yes / no / unknown |
| Moment Portfyl became aware (UTC); the 72 h clock starts here | |
| Supervisory authority (UOOU) notified? Deadline (UTC) / sent (UTC) / reference | |
| If later than 72 h: reason for the delay | |
| High risk to individuals, so data subjects told (Art. 34)? Which exception, if not | |
| Customers told (status page / e-mail)? Who approved the text | |
| Processors told or to tell us (Google Cloud, Neon, Cloudflare, Firebase, Brevo, Stripe)? | |
| Decision owner and date | |
| Rationale | |

## Action items

Every item needs one owner, a due date and a tracking link (issue, plan file or
commit). Prefer fixes that remove the cause over reminders.

| # | Action | Type (prevent / detect / respond) | Owner | Due | Tracking link | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | todo |
| 2 | | | | | | todo |

## Follow-up verification

- Date to check that the actions work (alert fires in a test, runbook step
  followed in a drill, test fails without the fix): `YYYY-MM-DD`
- Checked by / result:
- Runbooks, alerts or tests changed (paths):

## On-call

Portfyl is run by one person, so on-call is simple and written down here so it
is not left to memory.

- **On-call = the founder** (Jakub Zoubek, `support@portfyl.com` is the
  contact for incident reports).
- **Deputy: none during the private beta** (founder's decision 2026-12-19, risk
  accepted). A cloud scheduled Claude task reads Sentry and checks the public
  website every day at 7:30 Czech time (https://claude.ai/code/routines/trig_014Jmd9jufoddvFdwYt7jSAC; first run
  2026-12-19, all OK). It may prepare a fix as a draft pull request, never merges or
  deploys, and cannot see inside the signed-in app. It is a watcher, not a deputy:
  it cannot decide on a breach notification. Name a person before the public launch.
- The 72 hour GDPR clock (see the playbook) runs regardless of who is on call.

Severity to response times, **approved by the founder on 2026-12-19**. Times are
from the moment the alert or report arrives; hours are Czech local time. The
playbook's "First 30 minutes" describes what to do once someone has started.

| Severity | Acknowledge and assign lead | First containment step | Status update cadence | Post-mortem due |
| --- | --- | --- | --- | --- |
| SEV-1 | within 2 hours between 8:00 and 21:00; at night by the next morning | within 30 minutes of starting (playbook) | at least every 2 hours while open and awake | within 5 working days |
| SEV-2 | by the next day | next day | at least daily while open | within 10 working days |
| SEV-3 | within 3 working days | when scheduled | when the status changes | optional, a short note is enough |

When uncertain between two levels, start at the higher one (playbook).

## Related

- Architecture: [[Secrets and security]] · [[Deploy and operations]]
- Docs: [[operations/security-incident-response]] · [[operations/incident-tabletop-2026-09-09]]
