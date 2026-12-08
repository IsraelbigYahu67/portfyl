# Undoing deleted transactions: soft delete or a wider undo (audit item 43)

Status: design only, nothing implemented. Written 2026-12-08 for roadmap wave W4.
Decision needed from the founder: whether "I deleted a transaction by mistake"
is a problem worth a migration (see "Recommendation").

## Today

- `DELETE /api/portfolio/transactions/{id}` deletes one row for good. Broker-managed
  rows (`t212_api`, `t212_csv`) are refused with 409.
- `DELETE /api/portfolio/transactions` ("clear all") deletes every row of the
  portfolio for good, cancels its open history runs and resets the Trading 212
  coverage frontiers so the next sync re-walks the history.
- The only undo is the single-use recovery point of the latest file import
  (`backend/import_undo.py`): a compressed snapshot of the portfolio before and a
  fingerprint after the import, kept 24 hours in `workspace_settings`
  (`import_undo:<portfolio public id>`), refused with 409 as soon as the data
  differs from what the import left. Cash entries are transactions too, so
  deleting a cash entry is just as final.
- Deleting is audited only for imports (`portfolio.import.*`), not per row.

## Option (a): soft delete with a new column

A nullable `transactions.deleted_at` (and who/why if wanted). A delete sets it, an
"undo delete" clears it, a purge job removes rows after N days.

What it costs (this is why it is not a quick change):

- **Migration.** One expand step (add the column, nullable), then code, never a
  destructive step. Needs the migration slot that `w4-money` holds in W4
  (`backend/alembic/versions/`, `EXPECTED_ALEMBIC_HEAD`), so it can only follow it.
- **Every reader must hide deleted rows.** About 120 query sites over
  `Transaction` in 17 modules (`_portfolio_txns`, `_scope_txns`, analytics, jobs,
  `t212_sync`, `ledger_import`, `import_undo`, `workspace_export`, `demo_cleanup`,
  capacity counting in `entitlements`...). One missed site shows a deleted trade in
  a total. The safest shape is to route all of them through one filtered helper and
  add a test that greps for raw `query(Transaction)`; that refactor is most of the
  work.
- **Unique keys.** Migration 0016's partial unique index on
  `(workspace_id, portfolio_id, source, source_event_stream, source_event_id)` would
  also cover soft-deleted rows. For file/manual rows that is fine; the index and the
  duplicate check in `import_workflow` (dedupe by canonical row identity) must be
  told whether a deleted row still blocks a re-import. Needs a decision.
- **Erasure and retention.** Portfyl promises immediate deletion on account
  deletion and a short backup retention (privacy policy, `docs/compliance/`,
  `erasure_records`, `data_retention.py`). A soft-deleted row is still personal
  financial data: account deletion and the purge job must hard-delete it, the
  retention text and the data-processing inventory must name the extra period, and
  the data export must decide whether to include it. This is a legal change, not
  only code (wave W5 territory).
- **Capacity limits and plan counts** (`transactions`, `active_positions`) must
  exclude deleted rows, or a user cannot free quota by deleting.
- **Undo UI.** A toast or a "Recently deleted" list per portfolio, in all nine
  languages, plus audit events `transaction.deleted` / `transaction.restored`.

## Option (b): widen the existing guarded undo

Reuse the snapshot machinery for the destructive ledger actions: clear-all first
(the costly mistake), then single deletes.

- Take `capture_portfolio_state` before the delete and `save_undo_snapshot` as the
  import does; a "restore" endpoint behaves like `POST /import-csv/undo`.
- **No migration**, no change to the other 120 query sites, no new personal-data
  store (the snapshot already lives in `workspace_settings`, is erased with the
  workspace and expires after 24 hours).
- **One slot per portfolio is the catch.** The key `import_undo:<portfolio>` holds
  a single point, so a delete would overwrite the import's undo point. Use a second
  key (`ledger_undo:<portfolio>`) with the same payload and the same
  "unchanged since" guard, so both exist independently.
- **Not safe to do small.** Clear-all also cancels sync runs and resets coverage
  frontiers; a restore has to put those back (the snapshot already stores
  `t212_csv_covered_through`, but not run states or the other coverage fields), or
  restore would leave a connection that thinks it has no history. Restoring the
  rows without them silently double-counts on the next sync. That needs its own
  design and tests against the PostgreSQL suite.
- Single deletes of file/manual rows are easy; they are also the rarer mistake and
  have a cheap manual remedy (re-add the row).
- Snapshot size grows with the portfolio; a portfolio with tens of thousands of
  rows makes every single delete write a large setting row. Restrict it to
  clear-all, or to portfolios under a size limit.
- Needs the same UI, translations and audit events as (a).

## Why neither was built in W4

(b) is not small and safe: the restore of the sync state after "clear all" is the
hard part and has to be proven on PostgreSQL. (a) needs a migration slot and a
privacy decision. The import's undo already covers the most common mistake (a wrong
file).

## Recommendation

1. Do not build soft delete now. If it is wanted later, do it as its own wave after
   the `Float` to `Numeric` migration, behind one filtered query helper, with the
   erasure and retention text changed in the same change.
2. If "I cleared my portfolio by mistake" is a real support case, build (b) for
   **clear-all only**: second slot `ledger_undo:<portfolio>`, 24 hours, restore of
   rows, notes, corporate actions and the sync coverage fields, refusal when the
   data changed since. Test it in `tests/postgres/` with a Trading 212 connection.
3. Until then, make sure the delete dialogs for a single transaction, a cash entry and
   clear-all say plainly that deleting cannot be undone (not checked here: the only
   "cannot be undone" copy found is the account-deletion one).

## Related

- Architecture: [[Onboarding and CSV import]] · [[Account deletion and data lifecycle]]
- Code: [[import_undo]] · [[routers.portfolio]] · [[ledger_mutation]]
- Docs: [[superpowers/specs/2026-09-07-portfyl-onboarding-import-safety-design]]
