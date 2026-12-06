---
plan_format: 1
title: "Výmaz účtu vs. zálohy a Stripe (GDPR čl. 17)"
status: in-progress
created: 2026-12-06
approved: 2026-12-06
updated: 2026-12-06
branch: fix/erasure-backups
phases:
  - name: "Vlna 1 – Task 1: záznam o výmazu (tabulka, migrace, zápis při mazání)"
    status: done
  - name: "Vlna 2 – Task 2: smazání zákazníka ve Stripe (hned + denní opakování)"
    status: in-progress
  - name: "Vlna 2 – Task 3: znovu-výmaz po obnově ze zálohy (skript + runbook)"
    status: in-progress
  - name: "Vlna 2 – Task 4: texty pro uživatele, inventář, plán položky 39"
    status: in-progress
  - name: "Vlna 3 – integrace, ověření, nasazení"
    status: todo
needs_user:
  - "Právník potvrdí upravené věty v docs/legal (zálohy + Stripe, Task 4) a 30denní uchování záznamu o výmazu, než se texty zveřejní."
  - "Schválit produkční nasazení: migrace 0033 na Neonu (deploy/run-migrations.ps1) a pak deploy služby (Vlna 3)."
---

# Výmaz účtu vs. zálohy a Stripe – implementační plán

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Smazaný účet se nesmí vrátit ani obnovou databáze ze zálohy a jeho záznam zákazníka nesmí zůstat ve Stripe; všechno, co po smazání ještě chvíli zůstává, je pravdivě popsané v zásadách.

**Architecture:** Při každém výmazu vznikne v globální tabulce `erasure_records` malý záznam (jen náhodná UUID, čas, případně Stripe `cus_…`), atomicky ve stejné transakci jako výmaz. Ten záznam slouží dvěma věcem: (1) skript `deploy/reapply-erasures.py` ho po obnově ze zálohy přenese ze staré produkce do obnovené větve a výmaz zopakuje, (2) Stripe zákazník se smaže hned po commitu a když to selže, denní job to opakuje. Záznam se po 30 dnech maže (déle než nejdelší slíbená záloha, 7 dní). Šifrování s klíčem pro každého uživatele (crypto-shredding) **neděláme**: zálohy drží 6 h, slib je „nejvýše 7 dní“ a export položky 39 dostane stejný strop.

**Tech Stack:** FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (Neon), Stripe REST (`backend/stripe_client.py`), pytest.

**Spec:** Tato konverzace z 2026-12-06 a ověření `docs/compliance/2026-12-06-legal-review/overeni/05-mazani-ropa-dpia.md` (Neon PITR, Stripe Customer přežívá).

## Proč to stačí zákonu (krátce, není to právní rada)

| Povinnost (GDPR) | Jak ji plán plní |
|---|---|
| čl. 17 odst. 1 – výmaz bez zbytečného odkladu | Databáze se maže hned (už dnes); Stripe hned po commitu, jinak do 24 h jobem (Task 2). |
| čl. 5 odst. 1 písm. e) – omezení uložení | Zálohy max. 7 dní (Neon dnes 6 h, ověřeno zakladatelem 2026-12-06); export z položky 39 max. 7 dní (Task 4). |
| čl. 13 odst. 2 písm. a) – informovat o době uložení | Zásady i dialog mazání už uvádějí 7 dní; doplníme obnovu ze zálohy a Stripe (Task 4). |
| čl. 19 – oznámit výmaz příjemcům | Smazání Stripe Customer přes `DELETE /v1/customers/{id}` (Task 2). Stripe/Link jako merchant of record si transakční záznamy, které musí ze zákona držet, ponechává podle svých zásad. |
| čl. 5 odst. 2 – odpovědnost | Záznam o výmazu (bez osobních údajů kromě UUID) dokládá, že a kdy výmaz proběhl, a umožní ho zopakovat po obnově. |

Stripe docs (čteno 2026-12-06, https://docs.stripe.com/api/customers/delete): „Permanently deletes a customer. It cannot be undone. Also immediately cancels any active subscriptions… removes all credit card details“; smazaný zákazník jde dál načíst jen jako `{"id": …, "deleted": true}`. Managed Payments docs mazání Customer prodejcem nezakazují.

## Global Constraints

- `backend/database.py` `EXPECTED_ALEMBIC_HEAD` = `"0033_erasure_records"` ve stejném commitu jako migrace; `alembic heads` = přesně jedna hlava.
- Migrace jen přidává (expand-only): nová tabulka, žádná změna existujících sloupců.
- Databázová práce jen v `def` funkcích (ne `async def`); před pomalým voláním Stripe `database.release_connection(db)`.
- Do logů nikdy e-mail ani `cus_…`; logovat jen `erasure_records.id`, HTTP status a Stripe `code`.
- `ERASURE_RECORD_RETENTION = timedelta(days=30)`; záznam s nesmazaným Stripe zákazníkem se nemaže nikdy.
- Vlna 2 jsou tři paralelní worktree větve se vzájemně disjunktními soubory (viz File Structure); hotspoty (`alembic/versions/`, `database.py`) vlastní jen Task 1.
- Commity končí řádkem `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Před commitem `python scripts/build_obsidian_architecture.py` a commit `docs/architecture/generated/`.

## Review Focus

1. **Uživatel maže jen jeden ze dvou prostorů** → záznam má `user_id = NULL`, skript po obnově smaže jen ten prostor, ne uživatele (Task 1 test `..._keeps_user_id_null_when_account_stays`, Task 3 test `..._deletes_only_workspace_when_user_id_null`).
2. **Stripe je při mazání nedostupný nebo billing vypnutý** → naše data se smažou stejně, uživatel dostane úspěch, záznam čeká na job (Task 2 testy `..._stripe_failure_never_fails_the_deletion`, `..._billing_off_leaves_record_pending`).
3. **Zákazník už ve Stripe neexistuje (404 / `resource_missing`)** → bere se jako hotovo, žádné nekonečné opakování (Task 2 test `..._missing_customer_counts_as_deleted`).
4. **Skript po obnově spuštěn dvakrát nebo záznam už v cíli je** → idempotentní, žádná chyba, nic navíc (Task 3 test `..._is_idempotent`).
5. **`--since` bez časové zóny** → skript odmítne běžet (exit 2), aby se omylem nepoužil místní čas místo UTC (Task 3 test `..._rejects_naive_since`).

---

## File Structure

| Soubor | Task | Odpovědnost |
|---|---|---|
| `backend/alembic/versions/0033_erasure_records.py` (nový) | 1 | tabulka + granty pro `portfyl_runtime` |
| `backend/database.py` | 1 | `EXPECTED_ALEMBIC_HEAD` |
| `backend/models.py` | 1 | `ErasureRecord` |
| `backend/erasure_records.py` (nový) | 1 | `record_erasure`, `purge_expired_erasure_records` |
| `backend/account_deletion.py` | 1 | zápis záznamu v `_erase_workspace`, `DeletionResult.erasure_record_id` |
| `deploy/validate-restore.py` | 1 | `erasure_records` do `ALL_TABLES` |
| `docs/security/tenant-isolation-matrix.md` | 1 | nová globální tabulka bez RLS |
| `backend/tests/test_erasure_records.py` (nový), `backend/tests/test_account_deletion.py`, `backend/tests/postgres/test_runtime_role.py` | 1 | testy |
| `backend/stripe_client.py` | 2 | `delete_customer` |
| `backend/stripe_erasure.py` (nový) | 2 | `delete_stripe_customer`, `retry_pending_stripe_customer_deletions` |
| `backend/routers/account.py` | 2 | pokus o smazání hned po commitu |
| `backend/jobs.py` | 2 | denní opakování + purge záznamů v `account_deletion_cleanup_pass` |
| `backend/tests/test_stripe_erasure.py` (nový) | 2 | testy |
| `deploy/reapply-erasures.py` (nový) | 3 | znovu-výmaz po obnově |
| `docs/operations/neon-backup-restore.md` | 3 | nové kroky runbooku + strop retence 7 dní |
| `backend/tests/test_reapply_erasures.py` (nový) | 3 | testy |
| `docs/legal/zasady-ochrany-osobnich-udaju-cs.md`, `docs/legal/privacy-policy-en.md`, `docs/legal/security-cs.md`, `docs/legal/security-en.md` | 4 | texty pro uživatele |
| `docs/compliance/data-processing-inventory.md`, `docs/compliance/private-test-retention-policy.md` | 4 | inventář a retence |
| `docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md` (řádek položky 39) | 4 | strop 7 dní pro export |
| `docs/architecture/hubs/Account deletion and data lifecycle.md` | 4 | popis toku |

---

### Task 1: Záznam o výmazu

**Files:**
- Create: `backend/alembic/versions/0033_erasure_records.py`, `backend/erasure_records.py`, `backend/tests/test_erasure_records.py`
- Modify: `backend/models.py` (za `StripeEvent`), `backend/database.py:82`, `backend/account_deletion.py:483-534`, `deploy/validate-restore.py` (`ALL_TABLES`), `docs/security/tenant-isolation-matrix.md`
- Test: `backend/tests/test_account_deletion.py`, `backend/tests/postgres/test_runtime_role.py`

**Interfaces:**
- Produces:
  - `models.ErasureRecord` – `__tablename__ = "erasure_records"`; sloupce `id` (`_uuid_primary_key()`), `workspace_id` (`Uuid`, NOT NULL, index, **bez FK**), `user_id` (`Uuid`, NULL), `stripe_customer_id` (`String`, NULL), `stripe_customer_deleted_at` (`DateTime(timezone=True)`, NULL), `stripe_attempts` (`Integer`, NOT NULL, default 0), `erased_at` (`DateTime(timezone=True)`, NOT NULL, `server_default=func.now()`, index). Docstring: globální, ne-tenantová, jen ID, mimo RLS jako `stripe_events`.
  - `erasure_records.record_erasure(db: Session, *, workspace_id: UUID, user_id: UUID | None, stripe_customer_id: str | None, now: datetime) -> ErasureRecord` – `db.add` + `flush`, necommituje.
  - `erasure_records.purge_expired_erasure_records(db: Session, *, now: datetime, max_rows: int = 10_000) -> int` – smaže řádky s `erased_at < now - ERASURE_RECORD_RETENTION` **a** (`stripe_customer_id IS NULL` **nebo** `stripe_customer_deleted_at IS NOT NULL`); necommituje.
  - `erasure_records.ERASURE_RECORD_RETENTION = timedelta(days=30)`
  - `account_deletion.DeletionResult.erasure_record_id: UUID | None = None` (nové pole, poslední, s defaultem).

- [ ] **Step 1: Napiš padající testy** v `backend/tests/test_erasure_records.py` a `backend/tests/test_account_deletion.py`:

```python
def test_deletion_writes_erasure_record_with_user_and_stripe_customer(db_session, request_context):
    # workspace s BillingCustomer(stripe_customer_id="cus_x"), poslední prostor uživatele
    result = delete_workspace_now(...)  # stejný setup jako test_verified_owner_deletes_workspace_and_account_at_once
    rec = db_session.get(ErasureRecord, result.erasure_record_id)
    assert rec.workspace_id == ws_id and rec.user_id == user_id
    assert rec.stripe_customer_id == "cus_x" and rec.stripe_customer_deleted_at is None

def test_deletion_record_keeps_user_id_null_when_account_stays(db_session, request_context):
    # setup jako test_delete_keeps_account_when_another_workspace_remains
    assert rec.user_id is None and rec.stripe_customer_id is None

def test_failed_identity_deletion_writes_no_erasure_record(db_session, request_context):
    # setup jako test_failed_identity_deletion_leaves_everything_for_a_rollback; po rollbacku
    assert db_session.scalar(select(func.count()).select_from(ErasureRecord)) == 0

def test_legacy_purge_writes_erasure_record(db_session, request_context):
    # setup jako test_cleanup_purges_due_last_workspace_and_firebase_identity
    assert db_session.scalar(select(ErasureRecord.user_id)) == user_id

def test_purge_drops_only_old_records_without_pending_stripe(db_session):
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    old_done   = record(erased_at=now - timedelta(days=31), stripe=None)
    old_paid   = record(erased_at=now - timedelta(days=31), stripe="cus_a", deleted_at=now - timedelta(days=30))
    old_pending= record(erased_at=now - timedelta(days=90), stripe="cus_b", deleted_at=None)
    fresh      = record(erased_at=now - timedelta(days=29), stripe=None)
    assert purge_expired_erasure_records(db_session, now=now) == 2
    assert {r.id for r in all_records()} == {old_pending.id, fresh.id}
```

V `backend/tests/postgres/test_runtime_role.py` přidej `test_runtime_role_has_exact_grants_on_erasure_records` podle vzoru `test_runtime_role_has_exact_grants_on_stripe_events` s očekáváním `{"SELECT", "INSERT", "UPDATE", "DELETE"}`.

- [ ] **Step 2: Spusť je a ověř, že padají**

Run: `cd backend && python -m pytest tests/test_erasure_records.py tests/test_account_deletion.py -k "erasure" -v`
Expected: FAIL (`ImportError: ErasureRecord` / `erasure_records`).

- [ ] **Step 3: Implementuj model, modul a migraci.** Migrace `0033_erasure_records` (`down_revision = "0032_billing_notice_state"`): `create_table` + indexy `ix_erasure_records_workspace_id`, `ix_erasure_records_erased_at`, pak `GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE erasure_records TO portfyl_runtime`; downgrade REVOKE + drop. Žádné RLS (globální jako `stripe_events`). `database.py`: `EXPECTED_ALEMBIC_HEAD = "0033_erasure_records"`. `deploy/validate-restore.py`: přidat `"erasure_records"` do `ALL_TABLES` (ne do `TENANT_RLS_TABLES`). Matice: řádek pro globální tabulku bez RLS se zdůvodněním „jen náhodná UUID a Stripe id, nutné pro opakování výmazu po obnově“.

- [ ] **Step 4: Zapiš záznam v `_erase_workspace`.** Před `db.delete(workspace)` načti `BillingCustomer.stripe_customer_id` pro `workspace.id` (řádek odejde kaskádou s prostorem). Po posledním `flush` zavolej `record_erasure(db, workspace_id=workspace.id, user_id=user.id if other_memberships == 0 else None, stripe_customer_id=…, now=now)` a vrať `DeletionResult(..., erasure_record_id=rec.id)`. `delete_workspace_now` pole přenese přes `replace(result, refund=refund)` beze změny. Oprav docstring `delete_workspace_now` („There is no audit row…“) o větu, že vzniká `erasure_records` řádek bez osobních údajů.

- [ ] **Step 5: Spusť testy a ověř, že prochází**

Run: `cd backend && python -m pytest tests/test_erasure_records.py tests/test_account_deletion.py tests/test_restore_validation.py -v`
Expected: PASS. Pak `alembic heads` → jediná hlava `0033_erasure_records`. Pak PostgreSQL sada na **vlastní** instanci (jiný port/DB než ostatní sessions): `python -m pytest tests/postgres/test_runtime_role.py tests/postgres/test_account_privacy.py -v` → PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/alembic/versions/0033_erasure_records.py backend/database.py backend/models.py backend/erasure_records.py backend/account_deletion.py deploy/validate-restore.py docs/security/tenant-isolation-matrix.md backend/tests/ docs/architecture/generated/
git commit -m "feat(privacy): record every erasure so it survives a backup restore"
```

---

### Task 2: Smazání zákazníka ve Stripe

**Files:**
- Create: `backend/stripe_erasure.py`, `backend/tests/test_stripe_erasure.py`
- Modify: `backend/stripe_client.py` (protokol + `StripeClient`), `backend/routers/account.py:165-173`, `backend/jobs.py:1284-1340`

**Interfaces:**
- Consumes: `ErasureRecord`, `purge_expired_erasure_records`, `DeletionResult.erasure_record_id` (Task 1).
- Produces:
  - `StripeClientProtocol.delete_customer(self, customer_id: str) -> dict` – `DELETE /customers/{id}` přes `_request` (stejně jako `cancel_subscription`).
  - `stripe_erasure.delete_stripe_customer(db: Session, record: ErasureRecord, client: StripeClientProtocol, *, now: datetime) -> bool` – úspěch nebo `StripeError` se `status == 404` / `code == "resource_missing"` → `stripe_customer_deleted_at = now`, vrací `True`; jiná chyba → `stripe_attempts += 1`, `logger.warning` (id záznamu, status, code), vrací `False`; necommituje.
  - `stripe_erasure.retry_pending_stripe_customer_deletions(db: Session, client_factory: Callable[[], StripeClientProtocol], *, now: datetime, limit: int = 100) -> dict[str, int]` – klíče `pending`, `deleted`, `failed`, `skipped_billing_off`; když `client_factory()` vyhodí, vrátí `skipped_billing_off = pending` a nic nemění; po každém záznamu `db.commit()`; `logger.error` u záznamu s `stripe_attempts >= MAX_QUIET_ATTEMPTS`; klienta na konci zavře (`close`, jako `_teardown_subscription_before_erasure`).
  - `stripe_erasure.MAX_QUIET_ATTEMPTS = 5`

- [ ] **Step 1: Napiš padající testy** v `backend/tests/test_stripe_erasure.py` (falešný klient po vzoru `RecordingStripe` z `test_account_deletion.py`):

```python
def test_delete_marks_record_done(db_session): ...            # deleted_at == now, client.calls == [("delete_customer", "cus_x")]
def test_missing_customer_counts_as_deleted(db_session): ...  # StripeError(status=404, code="resource_missing") -> True, deleted_at set
def test_other_error_increments_attempts(db_session): ...     # StripeError(status=500) -> False, stripe_attempts == 1, deleted_at None
def test_retry_skips_done_and_null_records(db_session): ...   # jen záznamy se stripe_customer_id a bez deleted_at jdou do klienta
def test_billing_off_leaves_record_pending(db_session): ...   # factory raises RuntimeError -> {"skipped_billing_off": 1, ...}, nic nezměněno
def test_retry_logs_error_after_five_attempts(db_session, caplog): ...  # stripe_attempts=5 a další selhání -> ERROR v logu, bez "cus_" v textu
def test_endpoint_deletes_stripe_customer_after_commit(db_session, request_context): ...
def test_endpoint_stripe_failure_never_fails_the_deletion(db_session, request_context): ...  # Stripe 500 -> odpověď {"deleted": True}, záznam pending
def test_cleanup_job_retries_and_purges(db_session): ...      # account_deletion_cleanup_pass zavolá retry i purge
```

- [ ] **Step 2: Spusť je a ověř, že padají**

Run: `cd backend && python -m pytest tests/test_stripe_erasure.py -v`
Expected: FAIL (`ModuleNotFoundError: stripe_erasure`).

- [ ] **Step 3: Implementuj `delete_customer` a `stripe_erasure.py`** podle Interfaces.

- [ ] **Step 4: Napoj router.** V `delete_workspace` po commitu (vedle `farewell`): když `result.erasure_record_id` a záznam má `stripe_customer_id`, `release_connection(db)`, pak v `try` postav klienta z `stripe_client_factory`, zavolej `delete_stripe_customer`, `db.commit()`; jakákoli výjimka → `db.rollback()` + `logger.warning`, odpověď se nemění. Docstring `get_stripe_client_factory` doplň o mazání zákazníka.

- [ ] **Step 5: Napoj job.** V `account_deletion_cleanup_pass` po `purge_due_workspace_deletions`: `retry_pending_stripe_customer_deletions(db, factory, now=…)`, kde `factory` staví klienta stejně jako pass `billing_reconcile` (`billing_sync.make_stripe_client`); pak `purge_expired_erasure_records(db, now=…)` před stávajícím `db.commit()`; přidej řádek `log.info("erasure_records stripe_pending=%d stripe_deleted=%d stripe_failed=%d purged=%d", …)`. Selhání Stripe nesmí shodit ostatní části passu.

- [ ] **Step 6: Spusť testy**

Run: `cd backend && python -m pytest tests/test_stripe_erasure.py tests/test_account_deletion.py tests/test_billing.py tests/test_event_loop_not_blocked.py -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/stripe_client.py backend/stripe_erasure.py backend/routers/account.py backend/jobs.py backend/tests/test_stripe_erasure.py docs/architecture/generated/
git commit -m "feat(privacy): delete the Stripe customer with the account, retry daily"
```

---

### Task 3: Znovu-výmaz po obnově ze zálohy

**Files:**
- Create: `deploy/reapply-erasures.py`, `backend/tests/test_reapply_erasures.py`
- Modify: `docs/operations/neon-backup-restore.md`

**Interfaces:**
- Consumes: tabulka `erasure_records` (Task 1, sloupce viz tam).
- Produces:
  - CLI: `python deploy/reapply-erasures.py --source-url-env OLD_PROD_URL --target-url-env RESTORE_DATABASE_URL --since 2026-12-06T10:00:00+00:00 [--apply]`; bez `--apply` jen spočítá (dry run). Výstup jeden JSON řádek `{"apply": bool, "records": n, "workspaces_deleted": n, "users_deleted": n}`, exit 0; `--since` bez zóny → exit 2.
  - `reapply_erasures(source: Connection, target: Connection, *, since: datetime, apply: bool) -> dict[str, int | bool]` – načte ze zdroje `erasure_records` s `erased_at >= since`; v cíli vloží chybějící záznamy (podle `id`), smaže `workspaces` s `id IN (...)` a `users` s `id IN (...)` (jen nenulová `user_id`); kaskády FK udělají zbytek. SQL přes SQLAlchemy Core s `bindparam(..., expanding=True)` (běží na PostgreSQL i v SQLite testu).

- [ ] **Step 1: Napiš padající testy** (`importlib` načtení skriptu jako v `test_restore_validation.py`; dvě SQLite in-memory databáze s `Base.metadata.create_all` a `PRAGMA foreign_keys=ON`):

```python
def test_reapply_deletes_workspace_and_user_erased_after_since(): ...       # cíl má ws+user+portfolio, zdroj má záznam -> v cíli nic z toho
def test_reapply_deletes_only_workspace_when_user_id_null(): ...           # user zůstane, jeho druhý prostor zůstane
def test_reapply_ignores_records_before_since(): ...
def test_reapply_dry_run_changes_nothing(): ...                            # counts > 0, cíl beze změny
def test_reapply_is_idempotent(): ...                                      # druhé spuštění: workspaces_deleted == 0, žádná chyba
def test_reapply_copies_pending_stripe_record_into_target(): ...           # stripe_customer_id + deleted_at None přežije do cíle (job ho dokončí)
def test_cli_rejects_naive_since(): ...                                    # main([... "--since", "2026-12-06T10:00:00"]) == 2
```

- [ ] **Step 2: Spusť je a ověř, že padají**

Run: `cd backend && python -m pytest tests/test_reapply_erasures.py -v`
Expected: FAIL (soubor skriptu neexistuje).

- [ ] **Step 3: Implementuj `deploy/reapply-erasures.py`** podle Interfaces; `main(argv: list[str] | None = None) -> int`; připojení přes `create_engine(os.environ[env])`; cílové změny v jedné transakci.

- [ ] **Step 4: Uprav runbook `docs/operations/neon-backup-restore.md`:**
  - Nová sekce „Retention cap“ pod úvodem: PITR historie musí zůstat **≤ 7 dní**, protože to slibují zásady (čl. 6), podmínky a dialog mazání; dnes **6 h**, ověřeno zakladatelem v konzoli 2026-12-06. Přechod na plán s delší historií = nejdřív ručně nastavit retenci ≤ 7 dní.
  - Nový krok **6a** (po validaci, před smoke testem): `reapply-erasures.py` ze staré produkce (owner role) do obnovené větve, s `--since` = časem obnovy ze stage 2; nejdřív dry run, pak `--apply`; výstup zapsat do záznamu drillu.
  - Ke kroku 8: spustit `--apply` znovu těsně před přepnutím `DATABASE_URL` a ještě jednou hned po něm (stará větev stále existuje podle kroku 9), aby se nezapomněly výmazy z mezidobí.
  - Do šablony záznamu drillu přidat řádek `reapply-erasures.py output:`.

- [ ] **Step 5: Spusť testy**

Run: `cd backend && python -m pytest tests/test_reapply_erasures.py tests/test_restore_validation.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add deploy/reapply-erasures.py backend/tests/test_reapply_erasures.py docs/operations/neon-backup-restore.md docs/architecture/generated/
git commit -m "feat(ops): re-apply account erasures after a database restore"
```

---

### Task 4: Texty pro uživatele, inventář, strop exportu

Jen dokumentace, žádný kód. Věty jsou návrh pro právníka (viz `needs_user`).

**Files:**
- Modify: `docs/legal/zasady-ochrany-osobnich-udaju-cs.md:163,192`, `docs/legal/privacy-policy-en.md:163,192`, `docs/legal/security-cs.md:39-41`, `docs/legal/security-en.md:43-45`, `docs/compliance/data-processing-inventory.md:~158`, `docs/compliance/private-test-retention-policy.md:23`, `docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md:104`, `docs/architecture/hubs/Account deletion and data lifecycle.md`

- [ ] **Step 1: Zásady (CS i EN), řádek „Zálohy databáze“** – za stávající větu doplň: CS „Kdybychom databázi obnovovali ze zálohy, účty smazané po okamžiku obnovy před spuštěním znovu vymažeme.“ / EN „If we ever restore the database from a backup, accounts deleted after the restore point are erased again before it goes live.“ Do výčtu, co po smazání zůstává (u Stripe), doplň: CS „Váš záznam zákazníka u Stripe smažeme spolu s účtem. Stripe (Link) jako obchodník (merchant of record) uchovává záznamy o platbách, které musí uchovávat podle zákona, podle svých zásad.“ / EN ekvivalent. Nový řádek tabulky retence: „Záznam o výmazu | jen náhodné identifikátory a čas výmazu, 30 dní, abychom výmaz mohli zopakovat po obnově ze zálohy a doložit ho“ (CS i EN).

- [ ] **Step 2: Bezpečnostní stránky (CS i EN)** – stejná věta o obnově ze zálohy za větu o 7 dnech.

- [ ] **Step 3: Inventář a retenční politika** – `erasure_records` (globální, jen UUID + Stripe id, 30 dní, purge v `account_deletion_cleanup`); Stripe Customer se maže s účtem (hned, jinak denní job); Neon PITR 6 h ověřeno 2026-12-06, strop 7 dní.

- [ ] **Step 4: Roadmapa, položka 39** – „s retencí 30 dní“ nahraď „s retencí **nejvýše 7 dní** (slib v zásadách čl. 6 a v dialogu mazání; delší retence jen po samostatném rozhodnutí o šifrování s klíčem pro každého uživatele, viz `2026-12-06-portfyl-erasure-backups.md`)“. Pak `plans check docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md` → bez chyb.

- [ ] **Step 5: Hub** – v sekci výmazu doplň `erasure_records`, smazání Stripe zákazníka a krok 6a runbooku; odkazy `[[erasure_records]]`, `[[stripe_erasure]]`, `[[operations/neon-backup-restore]]`.

- [ ] **Step 6: Ověř a commitni**

Run: `python scripts/build_obsidian_architecture.py --report` → žádné nové rozbité odkazy z těchto souborů; `cd frontend && npm test -- --run src/components/DataPrivacySettings.test.jsx` → PASS (text dialogu se nemění).

```bash
git add docs/legal/ docs/compliance/ docs/superpowers/plans/2026-12-03-portfyl-vibe-gaps-roadmap.md "docs/architecture/hubs/Account deletion and data lifecycle.md" docs/architecture/generated/
git commit -m "docs(privacy): tell users about restore re-erasure and Stripe deletion; cap backup export at 7 days"
```

---

### Vlna 3: Integrace, ověření, nasazení

- [ ] **Step 1:** Slouč větve Tasků 2–4 do `fix/erasure-backups` (Task 1 už tam je); konflikty v `docs/architecture/generated/` vyřeš přegenerováním.
- [ ] **Step 2:** Rebase na aktuální `main`; pokud mezitím přibyla migrace, přečísluj `0033` a uprav `EXPECTED_ALEMBIC_HEAD`; `alembic heads` = jedna hlava = konstanta.
- [ ] **Step 3:** Plné sady: `cd backend && python -m pytest tests/ --ignore=tests/postgres -q` a `python -m pytest tests/postgres/ -q` (vlastní test-postgres instance) → obě zelené; `python scripts/build_obsidian_architecture.py --verify` → exit 0.
- [ ] **Step 4:** Merge do lokálního `main`. **Nasazení jen po schválení zakladatele:** migrační Job (`deploy/run-migrations.ps1`), pak deploy služby podle `deploy/cloudrun.md`; po nasazení ověř v logu `account_deletion_cleanup` řádek `erasure_records …`.
- [ ] **Step 5:** Aktualizuj tuto hlavičku (fáze, `status: done`, `updated`), odeber splněné `needs_user`, `plans check` na tento soubor.

## Related

- [[Account deletion and data lifecycle]]
- [[operations/neon-backup-restore]]
- `docs/compliance/2026-12-06-legal-review/overeni/05-mazani-ropa-dpia.md`
