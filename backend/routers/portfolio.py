from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile, File
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from typing import Annotated, List
from dataclasses import dataclass, field
import yfinance as yf
import numpy as np
import pandas as pd
import pytz
import functools
import io
import logging
import math
import os
import re
import time
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from uuid import UUID

from database import get_db, release_connection, release_request_connections
from edition import edition_from_env
from entitlements import (
    enforce_capacity_locked,
    ensure_count_limit,
    ensure_final_count_limit,
    require_capacity,
    require_capability,
    resolve_entitlements,
)
from models import BrokerConnection, BrokerSyncRun, Portfolio, TradeNote, Transaction
from cash_ledger import TRADE_TYPES, POSITION_TYPES, signed_cash
from schemas import TransactionCreate, TransactionResponse
import money
from fx import fetch_fx_to_czk, bulk_fetch_fx, fetch_fx_bounded, normalize_currency, subunit
from routers.portfolios import require_portfolio
from ticker_map import yf_symbol
from transaction_ordering import chronological_key
from ledger_mutation import acquire_workspace_ledger_lock, is_broker_managed
from cache import tenant_cache_key
from tenancy import (
    PortfolioScope,
    RequestContext,
    get_request_context,
    require_csrf,
    require_portfolio_scope,
)
import market_data
from import_workflow import build_preview, canonical_transaction, deduplicate_rows
from import_undo import (
    capture_portfolio_state,
    clear_undo_snapshot,
    load_undo_snapshot,
    restore_snapshot,
    save_undo_snapshot,
    snapshot_fingerprint,
    undo_status,
)
from audit import record_audit_event
from trials import check_broker
from portfolio_activation import clear_pending_portfolio
from importers import registry as import_registry
from importers.base import ImportFile, validate_rows
from importers.openfigi import OpenFigiUnavailable
import provider_budget
from list_paging import expose_total
from broker_sources import rows_broker

router = APIRouter(prefix="/portfolio", tags=["portfolio"])

MAX_IMPORT_BYTES = 5 * 1024 * 1024
IMPORT_SAMPLE_LIMIT = 20

# ---------------------------------------------------------------------------
# Trading 212 CSV normalisation
# ---------------------------------------------------------------------------

_T212_SIGNATURE = {"action", "no. of shares", "price / share", "ticker"}

_T212_BUY_ACTIONS = {
    "market buy", "limit buy", "stop buy", "buy"
}
_T212_SELL_ACTIONS = {
    "market sell", "limit sell", "stop sell", "sell"
}
# Cash movements mapped 1:1 onto ledger types (amount = |Total|, direction from type).
_T212_CASH_ACTIONS = {
    "deposit": "deposit",
    "withdrawal": "withdrawal",
    "interest on cash": "interest",
    "lending interest": "interest",
    "card debit": "card_debit",
    "spending cashback": "cashback",
}
def _is_t212(cols: set) -> bool:
    return _T212_SIGNATURE.issubset(cols) and bool({"time", "time (utc)"} & cols)


def _t212_action_to_type(action: str) -> str | None:
    a = action.strip().lower()
    if a in _T212_BUY_ACTIONS:
        return "buy"
    if a in _T212_SELL_ACTIONS:
        return "sell"
    if "dividend" in a:
        return "dividend"
    if a in _T212_CASH_ACTIONS:
        return _T212_CASH_ACTIONS[a]
    # Not a buy/sell/dividend/cash action. Lending interest is already mapped to
    # "interest" via _T212_CASH_ACTIONS; an unknown action returns None and the
    # caller reports it as an import error (it is not silently skipped).
    return None


def _t212_num(row, col) -> float | None:
    v = row.get(col)
    if v is None or pd.isna(v):
        return None
    try:
        number = float(v)
    except (TypeError, ValueError):
        return None
    # A cell such as "Infinity" parses as a float; it is not a usable number.
    return number if math.isfinite(number) else None


def _t212_str(row, col, default="") -> str:
    v = row.get(col)
    if v is None or pd.isna(v):
        return default
    s = str(v).strip()
    return s if s and s.upper() != "NAN" else default


def _t212_csv_provenance(row, txn_time, *, leg: str | None = None) -> dict:
    export_id = _t212_str(row, "id")
    source_event_id = f"{export_id}:{leg}" if export_id and leg else export_id or None
    return {
        "executed_at": txn_time.to_pydatetime(),
        "source_event_id": source_event_id,
        "source_event_stream": "csv_export",
        "source_instrument_id": _t212_str(row, "isin") or _t212_str(row, "ticker") or None,
    }


def _normalize_t212_detailed(df: pd.DataFrame) -> tuple[list[dict], int, list[str]]:
    """Convert a T212 DataFrame into a list of normalised row dicts.

    Everything in a T212 export settles in the account currency: the `Total`
    column is the exact cash impact (buy totals include the FX fee, sell totals
    are net of it), stored as cash_amount/cash_currency so trades move the cash
    pile. Deposits, withdrawals, interest, card debits and cashback become cash
    rows; a currency conversion becomes fx_out + fx_in (+ fee) legs.

    Returns (rows, skipped_count, validation_errors). Recognized informational
    summary rows may be skipped; malformed or unknown account events are
    reported as errors so a full-history replacement can fail before touching
    the database.
    """
    rows, skipped, errors = [], 0, []
    split_events: dict[tuple[str, str], dict] = {}
    for i, row in df.iterrows():
        row_num = i + 2  # CSV header occupies row 1
        raw_action = str(row.get("action", "")).strip()
        action_label = raw_action or "<missing action>"
        try:
            raw_time = row.get("time (utc)")
            if raw_time is None or pd.isna(raw_time):
                raw_time = row.get("time")
            txn_time = pd.to_datetime(str(raw_time), utc=True)
            txn_date = txn_time.date()
        except Exception:
            skipped += 1
            errors.append(f"Row {row_num} ({action_label}): invalid or missing timestamp")
            continue
        provenance = _t212_csv_provenance(row, txn_time)

        total = _t212_num(row, "total")
        total_ccy = _t212_str(row, "currency (total)", "CZK").upper()
        action_lc = raw_action.lower()

        if action_lc == "adr fee":
            shares = _t212_num(row, "no. of shares") or 0.0
            price = _t212_num(row, "price / share") or 0.0
            amount = abs(total) if total else abs(shares * price)
            currency = total_ccy if total and total_ccy else \
                normalize_currency(_t212_str(row, "currency (price / share)", "USD"))
            if amount <= 0:
                skipped += 1
                errors.append(f"Row {row_num} ({action_label}): ADR fee amount is missing")
                continue
            ticker = _t212_str(row, "ticker").upper()
            rows.append({"ticker": None, "name": None, "type": "fee",
                         "shares": 0.0, "price": 0.0, "amount": amount,
                         "currency": currency, "date": txn_date,
                         "notes": f"T212: ADR fee{f' ({ticker})' if ticker else ''}",
                         **provenance})
            continue

        if action_lc in {"stock split open", "stock split close"}:
            ticker = _t212_str(row, "ticker").upper()
            shares = _t212_num(row, "no. of shares")
            price = _t212_num(row, "price / share")
            if not ticker or shares is None or shares <= 0 or price is None:
                skipped += 1
                errors.append(
                    f"Row {row_num} ({action_label}): ticker, positive shares and price are required"
                )
                continue
            split_key = (ticker, txn_time.isoformat())
            event = split_events.setdefault(
                split_key, {"open": 0, "close": 0, "rows": [], "seen": set()}
            )
            leg = "open" if action_lc.endswith("open") else "close"
            currency = normalize_currency(_t212_str(row, "currency (price / share)", "USD"))
            rate = _t212_num(row, "exchange rate")
            fx_to_czk = money.t212_split_fx(currency, rate)
            split_row = {
                "ticker": ticker,
                "name": _t212_str(row, "name", ticker),
                "type": "split_open" if action_lc.endswith("open") else "split_close",
                "shares": abs(shares),
                "price": abs(price),
                "currency": currency,
                "date": txn_date,
                "notes": f"T212: {raw_action}",
                "fx_to_czk": fx_to_czk,
                "cash_amount": None,
                "cash_currency": None,
                **_t212_csv_provenance(row, txn_time, leg=leg),
            }
            # A leg repeated verbatim (the same export id, or the same business
            # fields when the export has no id) is a duplicate that import
            # de-duplication later drops, so it counts once. That keeps a split
            # in the overlap of two hand-joined exports valid, while a second,
            # different leg still fails the one-open-one-close check below.
            identity = canonical_transaction(split_row)
            if identity not in event["seen"]:
                event["seen"].add(identity)
                event[leg] += 1
                event["rows"].append(row_num)
            rows.append(split_row)
            continue

        if action_lc == "currency conversion":
            from_amt = _t212_num(row, "currency conversion from amount")
            from_ccy = _t212_str(row, "currency (currency conversion from amount)").upper()
            to_amt = _t212_num(row, "currency conversion to amount")
            to_ccy = _t212_str(row, "currency (currency conversion to amount)").upper()
            note = _t212_str(row, "notes", raw_action)
            if not from_amt or not from_ccy or not to_amt or not to_ccy:
                skipped += 1
                errors.append(
                    f"Row {row_num} ({action_label}): both currency-conversion legs are required"
                )
                continue
            if from_amt and from_ccy:
                rows.append({"ticker": None, "name": None, "type": "fx_out",
                             "shares": 0.0, "price": 0.0, "amount": abs(from_amt),
                             "currency": from_ccy, "date": txn_date, "notes": f"T212: {note}",
                             **_t212_csv_provenance(row, txn_time, leg="fx_out")})
            if to_amt and to_ccy:
                rows.append({"ticker": None, "name": None, "type": "fx_in",
                             "shares": 0.0, "price": 0.0, "amount": abs(to_amt),
                             "currency": to_ccy, "date": txn_date, "notes": f"T212: {note}",
                             **_t212_csv_provenance(row, txn_time, leg="fx_in")})
            if total:
                rows.append({"ticker": None, "name": None, "type": "fee",
                             "shares": 0.0, "price": 0.0, "amount": abs(total),
                             "currency": total_ccy, "date": txn_date,
                             "notes": "T212: Currency conversion fee",
                             **_t212_csv_provenance(row, txn_time, leg="fee")})
            continue

        txn_type = _t212_action_to_type(raw_action)
        if txn_type is None:
            skipped += 1
            errors.append(f"Row {row_num} ({action_label}): unsupported Trading 212 action")
            continue

        if txn_type in _T212_CASH_ACTIONS.values():
            if not total:
                skipped += 1
                errors.append(f"Row {row_num} ({action_label}): non-zero Total is required")
                continue
            if txn_type == "card_debit":
                merchant = _t212_str(row, "merchant name")
                category = _t212_str(row, "merchant category")
                note = f"Card: {merchant}" + (f" ({category})" if category else "") \
                    if merchant else "T212: Card debit"
            else:
                note = f"T212: {_t212_str(row, 'notes', raw_action)}"
            rows.append({"ticker": None, "name": None, "type": txn_type,
                         "shares": 0.0, "price": 0.0, "amount": abs(total),
                         "currency": total_ccy, "date": txn_date, "notes": note,
                         **provenance})
            continue

        # Trade / dividend rows
        ticker = _t212_str(row, "ticker").upper()
        shares = _t212_num(row, "no. of shares")
        price = _t212_num(row, "price / share")
        if not ticker or shares is None or price is None:
            skipped += 1
            errors.append(
                f"Row {row_num} ({action_label}): ticker, shares and price are required"
            )
            continue
        if not total:
            skipped += 1
            errors.append(f"Row {row_num} ({action_label}): non-zero Total is required")
            continue
        currency = normalize_currency(_t212_str(row, "currency (price / share)", "USD"))
        rate = _t212_num(row, "exchange rate")

        # fx_to_czk: exact from the export rather than a yfinance lookup
        # (the T212 conventions are documented in money.t212_trade_fx).
        fx_to_czk = money.t212_trade_fx(
            currency=currency, total_currency=total_ccy, txn_type=txn_type,
            total=total, shares=shares, price=price, exchange_rate=rate,
        )

        rows.append({
            "ticker": ticker,
            "name": _t212_str(row, "name", ticker),
            "type": txn_type,
            "shares": shares,
            "price": price,
            "currency": currency,
            "date": txn_date,
            "notes": f"T212: {raw_action}",
            "fx_to_czk": fx_to_czk,
            "cash_amount": abs(total) if total else None,
            "cash_currency": total_ccy if total else None,
            **provenance,
        })

    for (ticker, timestamp), event in split_events.items():
        if event["open"] != 1 or event["close"] != 1:
            row_labels = ", ".join(str(n) for n in event["rows"])
            errors.append(
                f"Row {row_labels} ({ticker} at {timestamp}): stock split requires "
                "exactly one open and one close leg"
            )

    return rows, skipped, errors


def _normalize_t212(df: pd.DataFrame) -> tuple[list[dict], int]:
    """Compatibility wrapper for callers that only need normalized rows."""
    rows, skipped, _ = _normalize_t212_detailed(df)
    return rows, skipped


@dataclass(frozen=True)
class _ParsedImport:
    format_name: str
    rows: list[dict]
    source_events: int
    skipped: int
    mandatory_replace: bool
    t212_covered_through: datetime | None
    skipped_reasons: dict[str, int] = field(default_factory=dict)
    account_ids: list[str] = field(default_factory=list)


def get_instrument_resolver():
    """Import-time instrument resolver factory; tests monkeypatch it."""
    from importers.instruments import DefaultInstrumentResolver
    return DefaultInstrumentResolver.from_env()


def _parse_plugin_import(plugin, upload: ImportFile) -> _ParsedImport:
    # Instrument resolution may call OpenFIGI; never hold a pooled DB
    # connection (taken by require_portfolio) across that outbound call.
    release_request_connections()
    try:
        result = plugin.parse(upload, get_instrument_resolver())
    except OpenFigiUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    errors = [*result.errors, *validate_rows(result.rows)]
    if errors:
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"{result.format_name} import failed validation; nothing was imported",
                "errors": errors[:100],
            },
        )
    if not result.rows:
        raise HTTPException(
            status_code=400,
            detail={"message": "Import validation failed", "errors": ["File contains no importable rows"]},
        )
    return _ParsedImport(
        format_name=result.format_name,
        rows=result.rows,
        source_events=result.source_events,
        skipped=result.skipped,
        mandatory_replace=False,
        t212_covered_through=None,
        skipped_reasons=dict(result.skipped_reasons),
        account_ids=list(result.account_ids),
    )


def _read_import_upload(file: UploadFile) -> bytes:
    # The import endpoints are plain defs (they run in the threadpool), so
    # read the already-spooled upload synchronously.
    content = file.file.read(MAX_IMPORT_BYTES + 1)
    if len(content) > MAX_IMPORT_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Upload exceeds the 5 MiB limit",
        )
    return content


_NATIVE_IMPORT_TYPES = ("buy", "sell", "dividend")


def _native_positive_number(row, column: str) -> float:
    """A finite number > 0. An empty cell reaches us as pandas NaN."""
    raw = row[column]
    try:
        number = float(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{column} must be a number, got {raw!r}") from None
    if not math.isfinite(number) or number <= 0:
        shown = "empty" if pd.isna(raw) else repr(raw)
        raise ValueError(f"{column} must be a finite number greater than 0 ({shown})")
    return number


def _parse_native_row(row) -> dict:
    """Validate one native-format CSV row; raises ValueError describing the first problem."""
    ticker = "" if pd.isna(row["ticker"]) else str(row["ticker"]).upper().strip()
    if not ticker or ticker == "NAN":
        raise ValueError("ticker is empty")

    txn_type = "" if pd.isna(row["type"]) else str(row["type"]).lower().strip()
    if txn_type not in _NATIVE_IMPORT_TYPES:
        raise ValueError(
            f"unsupported type {txn_type!r}; supported types: "
            f"{', '.join(_NATIVE_IMPORT_TYPES)}"
        )

    shares = _native_positive_number(row, "shares")
    price = _native_positive_number(row, "price")

    parsed_date = pd.to_datetime(row["date"])
    if pd.isna(parsed_date):
        raise ValueError("date is empty or invalid")

    currency = "USD"
    if pd.notna(row.get("currency")):
        currency = normalize_currency(row["currency"])
        if not re.fullmatch(r"[A-Z]{3}", currency):
            raise ValueError(f"currency must be a 3-letter code, got {currency!r}")

    return {
        "ticker": ticker,
        "type": txn_type,
        "shares": shares,
        "price": price,
        "currency": currency,
        "date": parsed_date.date(),
        "notes": (
            str(row["notes"])
            if "notes" in row and pd.notna(row.get("notes")) else None
        ),
    }


def _parse_import_content(content: bytes, filename: str = "") -> _ParsedImport:
    upload = ImportFile(filename=filename or "", content=content)
    try:
        plugin = import_registry.detect_format(upload)
    except import_registry.AmbiguousFormat as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if plugin is not None:
        return _parse_plugin_import(plugin, upload)

    try:
        df = pd.read_csv(io.StringIO(content.decode("utf-8-sig")))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}")

    df.columns = df.columns.str.lower().str.strip()
    cols = set(df.columns)
    skipped = 0
    rows: list[dict] = []
    mandatory_replace = False
    t212_covered_through = None

    if _is_t212(cols):
        format_name = "Trading 212"
        rows, skipped, errors = _normalize_t212_detailed(df)
        if errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Trading 212 import is not lossless; existing data was preserved",
                    "errors": errors[:100],
                },
            )
        time_col = "time (utc)" if "time (utc)" in df.columns else "time"
        t212_covered_through = (
            pd.to_datetime(df[time_col], utc=True).max().to_pydatetime().replace(tzinfo=None)
        )
        mandatory_replace = True
    else:
        format_name = "Native"
        required = {"date", "ticker", "type", "shares", "price"}
        missing = required - cols
        if missing:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Unrecognised CSV format. Missing columns: {', '.join(sorted(missing))}. "
                    "Expected either the native format (date, ticker, type, shares, price) "
                    "or a Trading 212 export."
                ),
            )
        errors = []
        for index, row in df.iterrows():
            try:
                rows.append(_parse_native_row(row))
            except Exception as exc:
                errors.append(f"Row {index + 2}: {exc}")
        if errors:
            raise HTTPException(
                status_code=400,
                detail={"message": "CSV validation failed", "errors": errors[:100]},
            )

    if not rows:
        raise HTTPException(
            status_code=400,
            detail={"message": "CSV validation failed", "errors": ["CSV contains no importable rows"]},
        )

    source = "t212_csv" if format_name == "Trading 212" else "csv"
    for row in rows:
        row["source"] = source

    return _ParsedImport(
        format_name=format_name,
        rows=rows,
        source_events=len(df),
        skipped=skipped,
        mandatory_replace=mandatory_replace,
        t212_covered_through=t212_covered_through,
    )


def _preview_sample(rows: list[dict]) -> list[dict]:
    fields = (
        "date", "ticker", "type", "shares", "price", "amount", "currency",
        "cash_amount", "cash_currency", "notes",
    )
    optional_fields = ("executed_at", "source_event_id")
    return [
        {
            key: (
                value.isoformat() if isinstance(value, (date, datetime))
                else value
            )
            for key in (*fields, *optional_fields)
            for value in [row.get(key)]
            if key in fields or value is not None
        }
        for row in rows[:IMPORT_SAMPLE_LIMIT]
    ]


def _fetch_price_and_info(ticker: str) -> tuple[float, str, str]:
    # Bounded + cached: see market_data. A delisted/thin ticker can no longer
    # hang the whole request, and repeat lookups (e.g. /summary right after
    # /holdings) hit the TTL cache instead of re-querying Yahoo.
    return market_data.quote(market_data.get_info(ticker), ticker)


def _pence_to_pounds(price: float, ccy: str) -> tuple[float, str]:
    """LSE quotes arrive in pence ('GBp'/'GBX') while FX rates are per pound:
    valuation must convert pence → pounds before applying the GBP rate, or the
    position is overstated 100x. Per-share *display* prices stay in pence (the
    frontend renders them with a 'p' suffix, matching the txn history)."""
    if (ccy or "") in ("GBp", "GBX"):
        return price / 100.0, "GBP"
    return price, ccy


def _portfolio_txns(db: Session, portfolio: Portfolio):
    return db.query(Transaction).filter(
        Transaction.portfolio_id == portfolio.id,
        Transaction.workspace_id == portfolio.workspace_id,
    )


def _scope_txns(db: Session, scope: PortfolioScope):
    """Transactions of every portfolio in the read scope (one, or all active
    ones), always pinned to the scope's workspace."""
    return db.query(Transaction).filter(
        Transaction.portfolio_id.in_(scope.ids),
        Transaction.workspace_id == scope.workspace_id,
    )


def _accepts_direct_portfolio(fn):
    """Let a read endpoint also be called with the old `portfolio=` keyword.

    The endpoints below take a `PortfolioScope`; other routers and the unit
    tests call them directly with one `Portfolio`, which is just a scope of
    one. FastAPI still sees the original signature (`functools.wraps`)."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        portfolio = kwargs.pop("portfolio", None)
        if portfolio is not None:
            kwargs["scope"] = PortfolioScope(
                (portfolio,), portfolio.workspace_id, False,
            )
        return fn(*args, **kwargs)
    return wrapper


def _received_dividend_in_currency(
    txn: Transaction, display_ccy: str | None, fx_cache: dict[str, float],
    display_fx: "_DisplayFx | None" = None,
) -> float:
    """The dividend cash actually received, in `display_ccy` (None: the
    instrument's own currency). With `display_fx` the paid amount converts at
    the pay date's rate, so a CZK-credited US dividend shows its dollar value
    in the USD view instead of being re-priced at today's koruna rate."""
    cash_ccy, paid_amount = signed_cash(txn)
    target_ccy = (display_ccy or txn.currency or cash_ccy).upper()
    if cash_ccy == target_ccy:
        return paid_amount
    trade_ccy = (txn.currency or "USD").upper()
    if display_fx is not None and display_fx.display == normalize_currency(target_ccy):
        snapshot = txn.fx_to_czk if cash_ccy == trade_ccy else None
        return paid_amount * display_fx.rate(cash_ccy, txn.date, snapshot)
    cash_rate = (txn.fx_to_czk if cash_ccy == trade_ccy and txn.fx_to_czk
                 else _live_fx_to_czk(cash_ccy, fx_cache))
    if target_ccy == trade_ccy and txn.fx_to_czk:
        target_rate = txn.fx_to_czk
    else:
        target_rate = _live_fx_to_czk(target_ccy, fx_cache)
    return paid_amount * cash_rate / target_rate


_HOLDING_SUM_FIELDS = ("shares", "cost", "cost_native", "dividends", "realized_pnl")


def _build_holdings(transactions: list, include_closed: bool = False,
                    display_ccy: str | None = None,
                    display_fx: "_DisplayFx | None" = None) -> dict:
    """Aggregate per-ticker shares, cost, dividends and realized P&L.

    Every portfolio in `transactions` is computed on its own
    (`_build_holdings_single`: its own average cost, its own sells, an oversell
    skipped inside it) and the results are then added up per ticker, so the
    average cost of a merged row is the quantity-weighted one and a sell never
    touches another portfolio's shares or cost. With rows from one portfolio
    the result is exactly what `_build_holdings_single` gives.

    display_ccy=None leaves money values in each txn's native currency (fine for
    the many callers that only read `shares`). Passing a currency converts every
    value into it at the rate of the transaction's own date (`_DisplayFx`)."""
    by_portfolio: dict = {}
    for txn in transactions:
        by_portfolio.setdefault(txn.portfolio_id, []).append(txn)
    if len(by_portfolio) <= 1:
        holdings = _build_holdings_single(
            transactions, include_closed=True,
            display_ccy=display_ccy, display_fx=display_fx,
        )
    else:
        if display_ccy and display_fx is None:
            # One converter over all rows, as before the split by portfolio.
            display_fx = _DisplayFx(display_ccy, transactions, {})
        holdings = {}
        for rows in by_portfolio.values():
            part = _build_holdings_single(
                rows, include_closed=True,
                display_ccy=display_ccy, display_fx=display_fx,
            )
            for ticker, h in part.items():
                merged = holdings.get(ticker)
                if merged is None:
                    holdings[ticker] = dict(h)
                    continue
                for field in _HOLDING_SUM_FIELDS:
                    merged[field] += h[field]
    if include_closed:
        return holdings
    return {k: v for k, v in holdings.items() if v["shares"] > 0.0001}


def _build_holdings_single(transactions: list, include_closed: bool = False,
                           display_ccy: str | None = None,
                           display_fx: "_DisplayFx | None" = None) -> dict:
    """`_build_holdings` for the rows of ONE portfolio (the original body)."""
    fx_fallback: dict[str, float] = {}
    if display_ccy and display_fx is None:
        display_fx = _DisplayFx(display_ccy, transactions, fx_fallback)
    holdings: dict[str, dict] = {}
    for txn in sorted(transactions, key=chronological_key):
        if txn.type not in POSITION_TYPES or not txn.ticker:
            continue  # cash rows (deposit/withdrawal/fee/interest/...) never affect holdings
        t = txn.ticker
        if display_ccy:
            fx = display_fx.rate(txn.currency, txn.date, txn.fx_to_czk)
        else:
            fx = 1.0
        if t not in holdings:
            # cost = cost basis in display currency (FX-applied). cost_native =
            # the same running total but FX-free, in the ticker's own currency,
            # so per-share prices (avg cost) can be shown natively (a US stock's
            # $150 avg stays $150, never converted to Kč).
            holdings[t] = {"shares": 0.0, "cost": 0.0, "cost_native": 0.0,
                           "dividends": 0.0, "realized_pnl": 0.0, "currency": txn.currency}
        if txn.type == "buy":
            holdings[t]["shares"] += txn.shares
            holdings[t]["cost"] += txn.shares * txn.price * fx
            holdings[t]["cost_native"] += txn.shares * txn.price
        elif txn.type == "sell":
            if holdings[t]["shares"] > 0:
                avg = holdings[t]["cost"] / holdings[t]["shares"]
                avg_native = holdings[t]["cost_native"] / holdings[t]["shares"]
                sold_shares = min(txn.shares, holdings[t]["shares"])
                holdings[t]["realized_pnl"] += sold_shares * (txn.price * fx - avg)
                holdings[t]["shares"] -= sold_shares
                holdings[t]["cost"] -= sold_shares * avg
                holdings[t]["cost_native"] -= sold_shares * avg_native
                holdings[t]["shares"] = max(0.0, holdings[t]["shares"])
                holdings[t]["cost"] = max(0.0, holdings[t]["cost"])
                holdings[t]["cost_native"] = max(0.0, holdings[t]["cost_native"])
        elif txn.type == "split_close":
            holdings[t]["shares"] = max(0.0, holdings[t]["shares"] - txn.shares)
        elif txn.type == "split_open":
            holdings[t]["shares"] += txn.shares
        elif txn.type == "dividend":
            holdings[t]["dividends"] += _received_dividend_in_currency(
                txn, display_ccy, fx_fallback, display_fx,
            )
    if include_closed:
        return holdings
    return {k: v for k, v in holdings.items() if v["shares"] > 0.0001}


def _active_position_count(transactions: list[Transaction]) -> int:
    by_portfolio: dict[UUID, list[Transaction]] = {}
    for transaction in transactions:
        by_portfolio.setdefault(transaction.portfolio_id, []).append(transaction)
    return sum(len(_build_holdings(rows)) for rows in by_portfolio.values())


# Last successful live rate per currency, process-wide. A quote hiccup must not
# silently become "1 Kč per USD" — that once rendered every position at ≈ -95%.
_LAST_GOOD_FX: dict[str, float] = {}


def _live_fx_to_czk(currency: str, cache: dict) -> float:
    c = normalize_currency(currency)
    if c == "CZK":
        return 1.0
    base, divisor = subunit(c)
    if divisor != 1.0:
        # GBX pence: the pound rate / 100 (Yahoo's GBXCZK=X is per pound).
        return _live_fx_to_czk(base, cache) / divisor
    if c in cache:
        return cache[c]
    try:
        info = market_data.get_info(f"{c}CZK=X")
        rate = info.get("regularMarketPrice") or info.get("currentPrice") or 0
        rate = float(rate) if rate else 0.0
    except Exception:
        rate = 0.0
    if rate <= 0:
        rate = fetch_fx_to_czk(c, datetime.now().date()) or _LAST_GOOD_FX.get(c) or 0.0
        if rate <= 0:
            # Truly cold start with no rate source at all. Don't cache or
            # remember the made-up 1.0 so the next lookup retries.
            logging.getLogger("portfyl.fx").warning(
                "No %s→CZK rate available (live quote, daily close and "
                "last-known-good all missing); falling back to 1.0", c)
            return 1.0
    _LAST_GOOD_FX[c] = rate
    cache[c] = rate
    return rate


class _DisplayFx(money.DisplayFx):
    """`money.DisplayFx` wired to this module's live-rate and history lookups
    (resolved at call time, so they stay patchable here)."""

    def __init__(self, display_ccy: str, transactions, live_cache: dict | None = None):
        super().__init__(
            display_ccy, transactions, live_cache,
            live_rate=lambda ccy, cache: _live_fx_to_czk(ccy, cache),
            history=lambda pairs: bulk_fetch_fx(pairs),
        )


# `GET /transactions` returns a plain list, so it cannot grow without bound:
# it answers with at most this many rows (newest first) unless the caller asks
# for fewer, or pages on with `offset`. The Transactions page itself uses the
# paged `/transactions/page`.
TRANSACTIONS_LIST_MAX = 5000


@router.get("/transactions", response_model=List[TransactionResponse])
def get_transactions(
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
    limit: Annotated[int, Query(ge=1, le=TRANSACTIONS_LIST_MAX)] = TRANSACTIONS_LIST_MAX,
    offset: Annotated[int, Query(ge=0)] = 0,
    response: Response = None,
):
    # Trade rows only -- cash rows (deposit/withdrawal/fee/interest, ticker=None)
    # belong to the Cash ledger, not the Transactions page. Un-filtered, they leaked
    # in as blank rows and crashed the page's ticker-filter (`t.ticker.toLowerCase()`
    # on null).
    query = _portfolio_txns(db, portfolio).filter(Transaction.type.in_(TRADE_TYPES))
    expose_total(response, query.count())  # X-Total-Count: the list may be a capped first page
    return (
        query
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


_TXN_SORT_COLUMNS = {
    "date": Transaction.date,
    "ticker": Transaction.ticker,
    "type": Transaction.type,
}


class _TransactionPageItem(TransactionResponse):
    """A transactions-page row: the usual fields plus its portfolio."""

    portfolio: dict | None = None


@router.get("/transactions/page")
@_accepts_direct_portfolio
def get_transactions_page(
    offset: int = 0,
    limit: int = 50,
    q: str | None = None,
    type: str | None = None,
    ticker: str | None = None,
    sort: str = "-date",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    if offset < 0:
        raise HTTPException(422, "offset must be >= 0")
    if limit not in (1, 25, 50, 100):
        raise HTTPException(422, "limit must be 1, 25, 50, or 100")

    sort_key = sort[1:] if sort.startswith("-") else sort
    if sort_key not in _TXN_SORT_COLUMNS:
        raise HTTPException(422, f"invalid sort: {sort!r}")
    if type and type not in TRADE_TYPES:
        raise HTTPException(422, f"invalid transaction type: {type!r}")

    query = _scope_txns(db, scope).filter(Transaction.type.in_(TRADE_TYPES))
    if q:
        like = f"%{q.lower()}%"
        query = query.filter(
            or_(
                func.lower(Transaction.ticker).like(like),
                func.lower(func.coalesce(Transaction.notes, "")).like(like),
            )
        )
    if type:
        query = query.filter(Transaction.type == type)
    if ticker:
        normalized_ticker = ticker.strip().upper()
        if normalized_ticker:
            query = query.filter(Transaction.ticker == normalized_ticker)

    total = query.count()
    column = _TXN_SORT_COLUMNS[sort_key]
    descending = sort.startswith("-")
    ordered_column = column.desc() if descending else column.asc()
    id_order = Transaction.id.desc() if descending else Transaction.id.asc()
    items = (
        query.order_by(ordered_column, id_order)
        .offset(offset)
        .limit(limit)
        .all()
    )

    # Each row names its portfolio, so the combined view can show a column and
    # target a later edit at the row's own portfolio.
    by_id = {p.id: p for p in scope.portfolios}

    def _row(item: Transaction) -> "_TransactionPageItem":
        row = _TransactionPageItem.model_validate(item)
        owner = by_id[item.portfolio_id]
        row.portfolio = {
            "id": str(owner.public_id), "name": owner.name, "color": owner.color,
        }
        return row

    return {
        "items": [_row(item) for item in items],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.post(
    "/transactions",
    response_model=TransactionResponse,
    dependencies=[Depends(require_capacity("transactions", Transaction))],
)
def create_transaction(
    txn: TransactionCreate,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    # All network first, holding neither the workspace lock nor a pooled
    # connection: a bad symbol used to be able to hang the POST for minutes
    # with every other write in the workspace queued behind the lock.
    release_connection(db)
    name = market_data.get_info(txn.ticker.upper()).get("shortName") or txn.ticker
    fx = fetch_fx_to_czk(txn.currency, txn.date)
    db_txn = Transaction(
        **txn.model_dump(exclude={"ticker"}),
        name=name,
        ticker=txn.ticker.upper(),
        fx_to_czk=fx,
        # Manual trades settle from the CZK cash pile like imported ones; without
        # a rate we leave settlement unset and signed_cash falls back to native.
        cash_amount=money.settlement_cash_amount(txn.shares, txn.price, fx),
        cash_currency="CZK" if fx else None,
        workspace_id=portfolio.workspace_id,
        portfolio_id=portfolio.id,
    )
    entitlements = resolve_entitlements(
        db,
        edition=edition_from_env(os.environ),
        workspace_id=portfolio.workspace_id,
        env=os.environ,
    )
    enforce_capacity_locked(
        db, portfolio.workspace_id, entitlements, "transactions", Transaction
    )
    existing_transactions = db.query(Transaction).filter(
        Transaction.workspace_id == portfolio.workspace_id
    ).all()
    ensure_final_count_limit(
        entitlements,
        "active_positions",
        current=_active_position_count(existing_transactions),
        final=_active_position_count([*existing_transactions, db_txn]),
    )
    db.add(db_txn)
    db.commit()
    db.refresh(db_txn)
    return db_txn


@router.delete("/transactions/{txn_id}")
def delete_transaction(
    txn_id: UUID,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    acquire_workspace_ledger_lock(db, portfolio.workspace_id)
    txn = _portfolio_txns(db, portfolio).filter(Transaction.public_id == txn_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if is_broker_managed(txn):
        raise HTTPException(
            status_code=409,
            detail="Broker-managed transactions cannot be deleted individually",
        )
    db.delete(txn)
    db.commit()
    return {"ok": True}


@router.delete("/transactions")
def clear_all_transactions(
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    acquire_workspace_ledger_lock(db, portfolio.workspace_id)
    deleted = _portfolio_txns(db, portfolio).delete(synchronize_session=False)
    history_runs = db.query(BrokerSyncRun).filter(
        BrokerSyncRun.workspace_id == portfolio.workspace_id,
        BrokerSyncRun.portfolio_id == portfolio.id,
    ).all()
    for run in history_runs:
        run.state = "cancelled"
        run.lease_token = None
        run.lease_expires_at = None
    connections = db.query(BrokerConnection).filter(
        BrokerConnection.workspace_id == portfolio.workspace_id,
        BrokerConnection.portfolio_id == portfolio.id,
        BrokerConnection.broker == "trading212",
    ).all()
    for connection in connections:
        connection.last_synced_at = None
        connection.t212_csv_covered_through = None
        connection.clear_history_coverage()
    portfolio.t212_csv_covered_through = None
    db.commit()
    return {"deleted": deleted}


@router.post("/import-csv/preview")
def preview_import_csv(
    file: UploadFile = File(...),
    replace: bool = False,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
    _context: RequestContext = Depends(get_request_context),
):
    """Parse and reconcile an upload without mutating portfolio data."""
    with provider_budget.for_workspace(portfolio.workspace_id):
        parsed = _parse_import_content(_read_import_upload(file), file.filename or "")
    current_rows = _portfolio_txns(db, portfolio).all()
    current_state = capture_portfolio_state(db, portfolio)
    preview = build_preview(
        current_rows=current_rows,
        incoming_rows=parsed.rows,
        requested_replace=replace,
        mandatory_replace=parsed.mandatory_replace,
        portfolio_public_id=str(portfolio.public_id),
        source_events=parsed.source_events,
        skipped=parsed.skipped,
        format_name=parsed.format_name,
        current_state_fingerprint=snapshot_fingerprint(current_state),
    )
    if preview["mode"] == "replace":
        preview["counts"]["notes_removed"] = len(current_state["notes"])
    else:
        preview["counts"]["notes_removed"] = 0
    rows_to_insert = preview.pop("rows_to_insert")
    preview["sample"] = _preview_sample(rows_to_insert)
    preview["sample_truncated"] = len(rows_to_insert) > IMPORT_SAMPLE_LIMIT
    preview["skipped_reasons"] = parsed.skipped_reasons
    # The broker the file comes from (None for native CSV), so the frontend
    # can put a second broker into its own portfolio.
    preview["broker"] = rows_broker(parsed.rows)
    return preview


def _bounded_fx_lookup(rows: list[dict]) -> dict:
    """Rates for the rows that lack one, within the request's FX budget
    (`fx.fetch_fx_bounded`): a slow or failing lookup yields no rates, the
    rows keep `fx_to_czk` empty and `fx_backfill` completes them later."""
    return fetch_fx_bounded(
        money.missing_fx_keys(rows),
        fetch=lambda pairs: bulk_fetch_fx(pairs),  # resolved at call time: patchable here
    )


def _prepare_import_transactions(
    rows: list[dict], portfolio: Portfolio, fx_map: dict | None = None,
) -> list[Transaction]:
    """Build `Transaction` rows with `fx_to_czk` filled where a rate is at hand.

    `fx_map` is a rate lookup done earlier, before the connection and the
    ledger lock were taken (`commit_import_csv`); without it the lookup runs
    here, bounded like there. This function itself never waits on Yahoo beyond
    that bound."""
    prepared_rows = [dict(row) for row in rows]
    if fx_map is None:
        fx_map = _bounded_fx_lookup(prepared_rows)
    prepared: list[Transaction] = []
    errors: list[str] = []
    for row in prepared_rows:
        try:
            money.fill_missing_fx([row], fx_map)
            money.require_finite_ledger_row(row)
            prepared.append(Transaction(
                **row,
                workspace_id=portfolio.workspace_id,
                portfolio_id=portfolio.id,
            ))
        except Exception as exc:
            errors.append(str(exc))
    if errors:
        raise HTTPException(
            status_code=400,
            detail={"message": "CSV validation failed", "errors": errors[:100]},
        )
    return prepared


def _check_import_capacity(
    db: Session,
    portfolio: Portfolio,
    prepared: list[Transaction],
    *,
    replace: bool,
) -> None:
    entitlements = resolve_entitlements(
        db,
        edition=edition_from_env(os.environ),
        workspace_id=portfolio.workspace_id,
        env=os.environ,
    )
    existing_transactions = db.query(Transaction).filter(
        Transaction.workspace_id == portfolio.workspace_id
    ).all()
    replaced_count = sum(
        transaction.portfolio_id == portfolio.id
        for transaction in existing_transactions
    ) if replace else 0
    ensure_count_limit(
        entitlements,
        "transactions",
        used=len(existing_transactions) - replaced_count,
        increase=len(prepared),
    )
    retained = (
        [row for row in existing_transactions if row.portfolio_id != portfolio.id]
        if replace else existing_transactions
    )
    ensure_final_count_limit(
        entitlements,
        "active_positions",
        current=_active_position_count(existing_transactions),
        final=_active_position_count([*retained, *prepared]),
    )


def _clear_t212_history_coverage(db: Session, portfolio: Portfolio) -> None:
    """A replace deletes every ledger row of the portfolio, including the
    provider-imported ones the connection's history frontiers vouch for and
    the T212 CSV rows `t212_csv_covered_through` vouches for. Forget both so
    the next sync re-walks and imports the whole history; a replacing T212
    export sets its own CSV coverage again right after this."""
    portfolio.t212_csv_covered_through = None
    for connection in db.query(BrokerConnection).filter(
        BrokerConnection.workspace_id == portfolio.workspace_id,
        BrokerConnection.portfolio_id == portfolio.id,
        BrokerConnection.broker == "trading212",
    ):
        connection.clear_history_coverage()
        connection.t212_csv_covered_through = None


def _delete_portfolio_transaction_rows(db: Session, portfolio: Portfolio) -> None:
    transaction_ids = [
        row_id for (row_id,) in db.query(Transaction.id).filter(
            Transaction.workspace_id == portfolio.workspace_id,
            Transaction.portfolio_id == portfolio.id,
        ).all()
    ]
    if transaction_ids:
        db.query(TradeNote).filter(
            TradeNote.workspace_id == portfolio.workspace_id,
            TradeNote.transaction_id.in_(transaction_ids),
        ).delete(synchronize_session="fetch")
    _portfolio_txns(db, portfolio).delete(synchronize_session="fetch")
    db.flush()


@router.post("/import-csv/commit")
def commit_import_csv(
    file: UploadFile = File(...),
    preview_id: str = "",
    replace: bool = False,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
    context: RequestContext = Depends(require_csrf),
):
    with provider_budget.for_workspace(portfolio.workspace_id):
        parsed = _parse_import_content(_read_import_upload(file), file.filename or "")
    # All outbound lookups first, holding neither a pooled connection nor the
    # workspace ledger lock (a stalled Yahoo call used to keep both, and every
    # other write of the workspace queued behind it). The rates are fetched for
    # every parsed row that lacks one, a superset of what the preview later
    # selects, bounded by `fx.import_fx_budget_seconds()`.
    release_connection(db)
    fx_map = _bounded_fx_lookup(parsed.rows)
    acquire_workspace_ledger_lock(db, portfolio.workspace_id)
    current_rows = _portfolio_txns(db, portfolio).all()
    before = capture_portfolio_state(db, portfolio)
    preview = build_preview(
        current_rows=current_rows,
        incoming_rows=parsed.rows,
        requested_replace=replace,
        mandatory_replace=parsed.mandatory_replace,
        portfolio_public_id=str(portfolio.public_id),
        source_events=parsed.source_events,
        skipped=parsed.skipped,
        format_name=parsed.format_name,
        current_state_fingerprint=snapshot_fingerprint(before),
    )
    if not preview_id or preview_id != preview["preview_id"]:
        raise HTTPException(
            status_code=409,
            detail="The file, import mode, or portfolio changed after preview. Preview again.",
        )

    rows_to_insert = preview["rows_to_insert"]
    if preview["mode"] == "append" and not rows_to_insert:
        counts = preview["counts"]
        return {
            "imported": 0,
            "duplicates_skipped": counts["duplicates_in_file"] + counts["duplicates_existing"],
            "projected": counts["projected"],
            "format": parsed.format_name,
            "mode": preview["mode"],
            "replaced": False,
            "undo": get_import_undo_status(db=db, portfolio=portfolio),
        }

    prepared = _prepare_import_transactions(rows_to_insert, portfolio, fx_map=fx_map)
    replace_effective = preview["mode"] == "replace"
    _check_import_capacity(db, portfolio, prepared, replace=replace_effective)
    try:
        if replace_effective:
            _delete_portfolio_transaction_rows(db, portfolio)
            _clear_t212_history_coverage(db, portfolio)
        db.add_all(prepared)
        if parsed.t212_covered_through is not None:
            portfolio.t212_csv_covered_through = parsed.t212_covered_through
            connection = db.query(BrokerConnection).filter(
                BrokerConnection.portfolio_id == portfolio.id,
                BrokerConnection.workspace_id == portfolio.workspace_id,
                BrokerConnection.broker == "trading212",
            ).first()
            if connection:
                connection.t212_csv_covered_through = parsed.t212_covered_through
        db.flush()
        after = capture_portfolio_state(db, portfolio)
        save_undo_snapshot(
            db,
            portfolio,
            before=before,
            after=after,
            mode=preview["mode"],
            imported=len(prepared),
            format_name=parsed.format_name,
        )
        record_audit_event(
            db,
            actor_user_id=context.user.id,
            workspace_id=portfolio.workspace_id,
            action="portfolio.import.committed",
            target_type="portfolio",
            target_id=str(portfolio.public_id),
            metadata={
                "format": parsed.format_name,
                "mode": preview["mode"],
                "imported": len(prepared),
                "duplicates_skipped": (
                    preview["counts"]["duplicates_in_file"]
                    + (preview["counts"]["duplicates_existing"] if not replace_effective else 0)
                ),
            },
        )
        if clear_pending_portfolio(db, portfolio):
            record_audit_event(
                db,
                actor_user_id=context.user.id,
                workspace_id=portfolio.workspace_id,
                action="onboarding.portfolio.activated",
                target_type="portfolio",
                target_id=str(portfolio.public_id),
                metadata={"kind": "csv_import"},
            )
        # Free-trial broker check: the import above is already complete, only
        # the plan of a repeat trial changes (best effort, own savepoint).
        check_broker(
            db,
            workspace_id=portfolio.workspace_id,
            broker="ibkr" if parsed.account_ids else "file",
            account_ids=parsed.account_ids,
            history_rows=parsed.rows,
            actor_user_id=context.user.id,
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Import rolled back: {exc}")

    duplicates_skipped = preview["counts"]["duplicates_in_file"]
    if not replace_effective:
        duplicates_skipped += preview["counts"]["duplicates_existing"]
    return {
        "imported": len(prepared),
        "duplicates_skipped": duplicates_skipped,
        "projected": preview["counts"]["projected"],
        "removed": preview["counts"]["removed"],
        "format": parsed.format_name,
        "mode": preview["mode"],
        "replaced": replace_effective,
        "events": parsed.source_events,
        "processed_events": parsed.source_events - parsed.skipped,
        # Rows stored without a rate (Yahoo was slow or had none): valued at
        # today's rate when read until the FX fill job completes them.
        "fx_pending": sum(1 for row in prepared if row.fx_to_czk is None),
        "undo": get_import_undo_status(db=db, portfolio=portfolio),
    }


@router.get("/import-csv/undo")
def get_import_undo_status(
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    status = undo_status(db, portfolio)
    if status.get("reason") == "expired":
        clear_undo_snapshot(db, portfolio)
        db.commit()
    return status


@router.post("/import-csv/undo")
def undo_import_csv(
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
    context: RequestContext = Depends(require_csrf),
):
    acquire_workspace_ledger_lock(db, portfolio.workspace_id)
    status = undo_status(db, portfolio)
    if not status["available"]:
        if status.get("reason") == "expired":
            clear_undo_snapshot(db, portfolio)
            db.commit()
            raise HTTPException(status_code=410, detail="The import undo window has expired")
        if status.get("reason") == "portfolio_changed":
            raise HTTPException(
                status_code=409,
                detail="Portfolio data changed after the import; undo was not applied",
            )
        raise HTTPException(status_code=404, detail="No import is available to undo")

    try:
        payload = load_undo_snapshot(db, portfolio)
        if payload is None:
            raise HTTPException(status_code=404, detail="No import is available to undo")
        restored = restore_snapshot(db, portfolio, payload["before"])
        clear_undo_snapshot(db, portfolio)
        record_audit_event(
            db,
            actor_user_id=context.user.id,
            workspace_id=portfolio.workspace_id,
            action="portfolio.import.undone",
            target_type="portfolio",
            target_id=str(portfolio.public_id),
            metadata={"format": payload["format"], "mode": payload["mode"], "restored": restored},
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Import undo rolled back: {exc}")
    return {"restored": restored, "undone": True}


# Compatibility helper for existing direct normalization tests. This function
# is intentionally no longer registered as an HTTP route; clients must use the
# preview/commit protocol above.
def import_csv(
    file: UploadFile = File(...),
    replace: bool = False,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
    _context: RequestContext = Depends(get_request_context),
):
    content = file.file.read()
    try:
        df = pd.read_csv(io.StringIO(content.decode("utf-8")))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {e}")

    df.columns = df.columns.str.lower().str.strip()
    cols = set(df.columns)

    imported, skipped, errors = 0, 0, []
    t212_covered_through = None

    new_rows: list[dict] = []

    if _is_t212(cols):
        fmt = "Trading 212"
        normalised, skipped, normalization_errors = _normalize_t212_detailed(df)
        if normalization_errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Trading 212 import is not lossless; existing data was preserved",
                    "errors": normalization_errors,
                },
            )
        # Drop verbatim repeats (e.g. the overlap of two exports joined by hand)
        # so a repeated row, a split included, is never stored twice.
        new_rows, _ = deduplicate_rows(normalised)
        time_col = "time (utc)" if "time (utc)" in df.columns else "time"
        # SQLite persists DateTime without timezone metadata; store a naive UTC
        # value and normalize it back to aware UTC inside broker sync.
        t212_covered_through = (
            pd.to_datetime(df[time_col], utc=True).max().to_pydatetime().replace(tzinfo=None)
        )
        # A T212 export is the broker's full history: importing one always
        # replaces the portfolio's data (user-chosen overwrite semantics) so the
        # cash ledger reconciles with the broker instead of double-counting.
        replace = True

    else:
        fmt = "Native"
        required = {"date", "ticker", "type", "shares", "price"}
        missing = required - cols
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"Unrecognised CSV format. Missing columns: {', '.join(sorted(missing))}. "
                       f"Expected either the native format (date, ticker, type, shares, price) "
                       f"or a Trading 212 export.",
            )
        for i, row in df.iterrows():
            try:
                new_rows.append(dict(
                    ticker=str(row["ticker"]).upper().strip(),
                    type=str(row["type"]).lower().strip(),
                    shares=float(row["shares"]),
                    price=float(row["price"]),
                    currency=normalize_currency(row.get("currency"))
                    if pd.notna(row.get("currency")) else "USD",
                    date=pd.to_datetime(row["date"]).date(),
                    notes=str(row["notes"])
                    if "notes" in row and pd.notna(row.get("notes")) else None,
                ))
            except Exception as e:
                errors.append(f"Row {i + 2}: {e}")

    if not new_rows:
        errors.append("CSV contains no importable rows")

    # Only now that the CSV has parsed and validated do we touch the database.
    # `replace` deletes the existing rows in the SAME transaction as the insert
    # so a malformed upload can never wipe the portfolio and leave nothing
    # behind (previously the delete was committed up-front).
    # Backfill FX only where the normaliser couldn't derive an exact rate from
    # the file itself (T212 rows carry their own; CZK rows are 1.0).
    fx_map = bulk_fetch_fx(money.missing_fx_keys(new_rows))
    prepared: list[Transaction] = []
    for r in new_rows:
        try:
            money.fill_missing_fx([r], fx_map)
            money.require_finite_ledger_row(r)
            r["source"] = "t212_csv" if fmt == "Trading 212" else "csv"
            prepared.append(Transaction(
                **r, workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id,
            ))
        except Exception as e:
            errors.append(str(e))

    if errors:
        db.rollback()
        raise HTTPException(status_code=400, detail={"message": "CSV validation failed", "errors": errors})

    acquire_workspace_ledger_lock(db, portfolio.workspace_id)
    entitlements = resolve_entitlements(
        db,
        edition=edition_from_env(os.environ),
        workspace_id=portfolio.workspace_id,
        env=os.environ,
    )
    workspace_total = db.query(Transaction).filter(
        Transaction.workspace_id == portfolio.workspace_id
    ).count()
    replaced_count = _portfolio_txns(db, portfolio).count() if replace else 0
    ensure_count_limit(
        entitlements,
        "transactions",
        used=workspace_total - replaced_count,
        increase=len(prepared),
    )
    existing_transactions = db.query(Transaction).filter(
        Transaction.workspace_id == portfolio.workspace_id
    ).all()
    retained_transactions = (
        [row for row in existing_transactions if row.portfolio_id != portfolio.id]
        if replace
        else existing_transactions
    )
    ensure_final_count_limit(
        entitlements,
        "active_positions",
        current=_active_position_count(existing_transactions),
        final=_active_position_count([*retained_transactions, *prepared]),
    )

    try:
        if replace:
            _portfolio_txns(db, portfolio).delete(synchronize_session=False)
            _clear_t212_history_coverage(db, portfolio)
        db.add_all(prepared)
        if t212_covered_through is not None:
            portfolio.t212_csv_covered_through = t212_covered_through
            connection = db.query(BrokerConnection).filter(
                BrokerConnection.portfolio_id == portfolio.id,
                BrokerConnection.workspace_id == portfolio.workspace_id,
                BrokerConnection.broker == "trading212",
            ).first()
            if connection:
                connection.t212_csv_covered_through = t212_covered_through
        db.flush()
        imported = len(prepared)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Import rolled back: {e}")

    return {"imported": imported, "skipped": skipped, "errors": errors, "format": fmt,
            "replaced": replace, "events": len(df), "processed_events": len(df) - skipped}


@router.get("/holdings")
@_accepts_direct_portfolio
def get_holdings(
    include_closed: bool = False,
    currency: str = "USD",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    transactions = _scope_txns(db, scope).all()
    if not transactions:
        return []

    display_ccy = currency.upper()
    display_fx = _DisplayFx(display_ccy, transactions)
    all_data = _build_holdings(transactions, include_closed=True, display_ccy=display_ccy,
                               display_fx=display_fx)
    active = {k: v for k, v in all_data.items() if v["shares"] > 0.0001}
    # Warm the quote cache for every ticker in one concurrent, deadline-bounded
    # batch so the per-ticker _fetch_price_and_info calls below all hit the
    # cache instead of fanning out serial Yahoo requests. FX pairs ride in the
    # same batch: submitted separately they queue behind leftover warm-up work,
    # miss their own deadline, and the display converts at a bogus rate.
    fx_ccys = {display_ccy} | {(t.currency or "USD").upper() for t in transactions}
    market_data.get_infos(
        list(all_data.keys()) + [f"{c}CZK=X" for c in fx_ccys if c != "CZK"])
    result = []
    total_value = 0.0
    fx_cache: dict[str, float] = {}
    disp_rate = _live_fx_to_czk(display_ccy, fx_cache)

    for ticker, data in active.items():
        price, name, ticker_ccy = _fetch_price_and_info(ticker)
        value_price, fx_ccy = _pence_to_pounds(price, ticker_ccy)
        live_fx = _live_fx_to_czk(fx_ccy, fx_cache) / disp_rate
        market_value = data["shares"] * value_price * live_fx
        cost_basis = data["cost"]
        pnl = market_value - cost_basis
        pnl_pct = (pnl / cost_basis * 100) if cost_basis > 0 else 0
        # avg_cost is a per-share price → native currency (matches current_price,
        # which is also native), so it never gets an incorrect Kč label.
        avg_cost = data["cost_native"] / data["shares"] if data["shares"] > 0 else 0
        result.append({
            "ticker": ticker,
            "name": name,
            "shares": round(data["shares"], 4),
            "avg_cost": money.round_money(avg_cost),
            "current_price": money.round_money(price),
            "market_value": money.round_money(market_value),
            "cost_basis": money.round_money(cost_basis),
            "pnl": money.round_money(pnl),
            "pnl_percent": round(pnl_pct, 2),
            "weight": 0.0,
            "currency": ticker_ccy,
            "dividends": money.round_money(data["dividends"]),
            "closed": False,
            **market_data.price_freshness(
                market_data.get_info(ticker), price,
                fetched_at=market_data.quote_fetched_at(ticker),
            ),
        })
        total_value += market_value

    for h in result:
        h["weight"] = round((h["market_value"] / total_value * 100) if total_value > 0 else 0, 2)

    if include_closed:
        closed = {k: v for k, v in all_data.items() if v["shares"] <= 0.0001}
        txn_names = {}
        txn_totals: dict[str, dict] = {}
        for txn in transactions:
            if txn.ticker not in txn_names and txn.name:
                txn_names[txn.ticker] = txn.name
            if txn.ticker in closed:
                t = txn_totals.setdefault(txn.ticker, {
                    "bought_val": 0.0, "sold_val": 0.0,
                    "bought_val_native": 0.0, "sold_val_native": 0.0,
                    "bought_sh": 0.0, "sold_sh": 0.0})
                fx = display_fx.rate(txn.currency, txn.date, txn.fx_to_czk)
                if txn.type == "buy":
                    t["bought_val"] += txn.shares * txn.price * fx
                    t["bought_val_native"] += txn.shares * txn.price
                    t["bought_sh"] += txn.shares
                elif txn.type == "sell":
                    t["sold_val"] += txn.shares * txn.price * fx
                    t["sold_val_native"] += txn.shares * txn.price
                    t["sold_sh"] += txn.shares

        for ticker, data in closed.items():
            totals = txn_totals.get(ticker, {})
            cost = totals.get("bought_val", 0)
            realized = data["realized_pnl"]
            pnl_pct = (realized / cost * 100) if cost > 0 else 0
            bought_sh = totals.get("bought_sh", 0)
            # Per-share buy/sell prices → native currency (like open holdings),
            # so a sold US position doesn't render its prices as Kč.
            avg_buy = totals.get("bought_val_native", 0) / bought_sh if bought_sh else 0
            avg_sell = totals["sold_val_native"] / totals["sold_sh"] if totals.get("sold_sh") else 0

            # Hypothetical P&L if the position had been held to today instead
            # of sold. Uses live price * live FX (so it tracks the user's
            # currency view), against the buy cost expressed in that currency.
            live_price, _, live_ccy = _fetch_price_and_info(ticker)
            value_live, fx_ccy = _pence_to_pounds(live_price, live_ccy)
            live_fx = _live_fx_to_czk(fx_ccy, fx_cache) / disp_rate
            if bought_sh and live_price > 0:
                hypothetical_value = bought_sh * value_live * live_fx
                pnl_if_held = hypothetical_value - cost
                pnl_if_held_pct = (pnl_if_held / cost * 100) if cost > 0 else 0
                # Delta vs. realized: positive means holding would have done better.
                pnl_if_held_delta = pnl_if_held - realized
            else:
                live_price = 0
                pnl_if_held = None
                pnl_if_held_pct = None
                pnl_if_held_delta = None

            result.append({
                "ticker": ticker,
                "name": txn_names.get(ticker, ticker),
                "shares": 0,
                "avg_cost": money.round_money(avg_buy),
                "current_price": money.round_money(avg_sell),
                "market_value": 0,
                "cost_basis": money.round_money(cost),
                "pnl": money.round_money(realized),
                "pnl_percent": round(pnl_pct, 2),
                "weight": 0.0,
                "currency": data.get("currency", "USD"),
                "dividends": money.round_money(data["dividends"]),
                "closed": True,
                # live_price shown natively (USD), alongside the native avg buy/sell.
                "live_price": money.round_money(live_price) if live_price else None,
                "pnl_if_held": money.round_money(pnl_if_held) if pnl_if_held is not None else None,
                "pnl_if_held_pct": round(pnl_if_held_pct, 2) if pnl_if_held_pct is not None else None,
                "pnl_if_held_delta": money.round_money(pnl_if_held_delta) if pnl_if_held_delta is not None else None,
            })

    return sorted(result, key=lambda x: (x.get("closed", False), -x["market_value"]))


@router.get("/summary")
@_accepts_direct_portfolio
def get_summary(
    currency: str = "USD",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    holdings = get_holdings(currency=currency, db=db, scope=scope)
    display_ccy = currency.upper()
    total_value = sum(h["market_value"] for h in holdings)
    total_invested = sum(h["cost_basis"] for h in holdings)
    unrealized_pnl = total_value - total_invested

    transactions = _scope_txns(db, scope).all()
    fx_fallback: dict[str, float] = {}
    display_fx = _DisplayFx(display_ccy, transactions, fx_fallback)

    def _txn_fx(t):
        return display_fx.rate(t.currency, t.date, t.fx_to_czk)

    total_dividends = sum(
        _received_dividend_in_currency(t, display_ccy, fx_fallback, display_fx)
        for t in transactions if t.type == "dividend"
    )
    total_interest = sum(
        (t.amount or 0.0) * _txn_fx(t) for t in transactions if t.type == "interest"
    )
    # A refunded fee (fee_refund) cancels the fee it pays back.
    total_fees = sum(
        (t.amount or 0.0) * _txn_fx(t) * (-1 if t.type == "fee_refund" else 1)
        for t in transactions if t.type in ("fee", "fee_refund")
    )

    # Realized P&L from FIFO-style avg-cost matching, mirroring the per-date
    # logic in /performance so the metric card matches the chart's latest point.
    # Keyed by (portfolio, ticker): a sell is matched against its own
    # portfolio's average cost only, never a blended one (combined view).
    shares_open: dict[tuple, float] = {}
    cost_open: dict[tuple, float] = {}
    realized_pnl = 0.0
    cum_buys_cost = 0.0
    for txn in sorted(transactions, key=chronological_key):
        fx = _txn_fx(txn)
        key = (txn.portfolio_id, txn.ticker)
        if txn.type == "buy":
            shares_open[key] = shares_open.get(key, 0.0) + txn.shares
            cost_open[key] = cost_open.get(key, 0.0) + txn.shares * txn.price * fx
            cum_buys_cost += txn.shares * txn.price * fx
        elif txn.type == "sell":
            prev = shares_open.get(key, 0.0)
            if prev > 0:
                avg = cost_open.get(key, 0.0) / prev
                sold = min(txn.shares, prev)
                realized_pnl += sold * (txn.price * fx - avg)
                shares_open[key] = prev - sold
                cost_open[key] = max(0.0, cost_open.get(key, 0.0) - sold * avg)
        elif txn.type == "split_close":
            shares_open[key] = max(
                0.0, shares_open.get(key, 0.0) - txn.shares
            )
        elif txn.type == "split_open":
            shares_open[key] = shares_open.get(key, 0.0) + txn.shares

    total_pnl = unrealized_pnl + realized_pnl + total_dividends + total_interest - total_fees
    total_pnl_pct = (total_pnl / cum_buys_cost * 100) if cum_buys_cost > 0 else 0

    # Day change — authoritative, reuses the movers 2-day-close logic across ALL
    # holdings. fx per holding is derived from the already-converted market_value
    # so it matches total_value exactly. Degrades to None on any data gap.
    day_change = None
    day_change_pct = None
    active_day = _build_holdings(transactions)
    closes_map = _two_day_closes(list(active_day.keys())) if active_day else {}
    if closes_map:
        rows = []
        mv_by_ticker = {h["ticker"]: h for h in holdings}
        for ticker, (start_px, end_px) in closes_map.items():
            shares = active_day[ticker]["shares"]
            h = mv_by_ticker.get(ticker)
            if not h or shares <= 0 or end_px <= 0:
                continue
            fx = h["market_value"] / (shares * end_px)  # native -> display currency
            rows.append({"shares": shares, "start": start_px, "end": end_px, "fx": fx})
        if rows:
            change, prev_value = aggregate_day_change(rows)
            day_change = money.round_money(change)
            day_change_pct = round(change / prev_value * 100, 2) if prev_value > 0 else None

    # Cash: guarded on external cashflows (deposit/withdrawal rows). A portfolio
    # with none (trades-only) does not surface cash at all -- net_worth ==
    # total_value -- avoiding a confusing negative/phantom cash figure for the
    # app's real trades-but-no-deposits user. When gated on, the displayed
    # "Cash" figure is FOLDED (balance + accrued interest) into one number so it
    # reconciles with net_worth; accrued is NOT added again below (no double-count).
    # The rule is applied per portfolio (`broker_cash.networth_cash`) and the
    # results are added up, so a combined figure is the sum of its parts. With
    # one portfolio this is exactly that portfolio's own figure.
    from broker_cash import networth_cash, preload_cash_inputs
    by_portfolio: dict = {}
    for t in transactions:
        by_portfolio.setdefault(t.portfolio_id, []).append(t)
    # Preloaded once for the whole scope: the rule's inputs (T212 snapshot,
    # interest rates) cost the same number of statements for 2 or 7 portfolios.
    inputs = preload_cash_inputs(db, scope.portfolios)
    parts = [
        networth_cash(db, p, by_portfolio.get(p.id, []), currency, inputs=inputs)
        for p in scope.portfolios
    ]
    cash_total = sum(c.amount for c in parts)
    accrued_total = sum(c.accrued for c in parts)
    sources = {c.source for c in parts}
    cash_source = sources.pop() if len(sources) == 1 else "mixed"
    if scope.is_combined:
        cash_as_of = None
        cash_updated_at = None
    else:
        cash_as_of = parts[0].as_of.isoformat() if parts[0].as_of else None
        cash_updated_at = (
            parts[0].updated_at.isoformat() if parts[0].updated_at else None
        )
    # cash_total already includes accrued interest -- do NOT add accrued_total again.
    net_worth = total_value + cash_total

    # Quote freshness: the newest quote time among usable prices, the worst
    # delay among open markets (a closed exchange's delay does not matter),
    # and every holding whose price is missing (valued at 0), stale, or only
    # the last known price because the provider is not answering. For those,
    # ``prices_fetched_at`` is the oldest fetch time, shown in the UI.
    priced = [h for h in holdings if h.get("price_status") not in ("missing", "stale")]
    quote_times = [h["price_as_of"] for h in priced if h.get("price_as_of")]
    delays = [h["price_delay_minutes"] for h in priced
              if h.get("price_status") in ("live", "delayed")
              and h.get("price_delay_minutes") is not None]
    price_issues = [
        {"ticker": h["ticker"], "status": h["price_status"]}
        for h in holdings if h.get("price_status") in ("missing", "stale", "last_known")
    ]
    last_known_fetches = [
        h["price_fetched_at"] for h in holdings
        if h.get("price_status") == "last_known" and h.get("price_fetched_at")
    ]

    return {
        "total_value": money.round_money(total_value),
        "total_invested": money.round_money(total_invested),
        "total_pnl": money.round_money(total_pnl),
        "total_pnl_percent": round(total_pnl_pct, 2),
        "day_change": day_change,
        "day_change_percent": day_change_pct,
        "total_dividends": money.round_money(total_dividends),
        "holdings_count": len(holdings),
        "last_updated": datetime.now().isoformat(),
        "cash": money.round_money(cash_total),
        "accrued_interest": money.round_money(accrued_total),
        "net_worth": money.round_money(net_worth),
        "cash_source": cash_source,
        "cash_as_of": cash_as_of,
        "cash_updated_at": cash_updated_at,
        "prices_as_of": max(quote_times) if quote_times else None,
        "price_delay_minutes": max(delays) if delays else None,
        "price_source": market_data.PRICE_SOURCE,
        "price_issues": price_issues,
        "prices_fetched_at": min(last_known_fetches) if last_known_fetches else None,
    }


def _ts_to_date_str(raw) -> str | None:
    """Normalize a yfinance date field (UNIX int or ISO/Timestamp) to YYYY-MM-DD."""
    if raw is None or raw == "":
        return None
    try:
        if isinstance(raw, (int, float)):
            return datetime.fromtimestamp(int(raw), timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        pass
    try:
        return pd.Timestamp(raw).strftime("%Y-%m-%d")
    except Exception:
        return None


def _pay_date_from_calendar(cal) -> str | None:
    """Fallback: pull next dividend pay date from a yfinance ``.calendar``."""
    if cal is None:
        return None
    try:
        if isinstance(cal, dict):
            raw = cal.get("Dividend Date") or cal.get("Ex-Dividend Date")
            if raw:
                return pd.Timestamp(raw).strftime("%Y-%m-%d")
        elif isinstance(cal, pd.DataFrame) and not cal.empty:
            cal_dict = cal.to_dict()
            for key, col in cal_dict.items():
                val = list(col.values())
                if not val:
                    continue
                if not isinstance(val[0], (pd.Timestamp, datetime)):
                    continue
                key_l = str(key).lower()
                if "dividend" in key_l or "pay" in key_l:
                    return val[0].strftime("%Y-%m-%d")
    except Exception:
        return None
    return None


# ccy -> (rate to USD, monotonic timestamp). Entries expire after the TTL.
_USD_FX_CACHE: dict[str, tuple[float, float]] = {}
_USD_FX_TTL_SECONDS = 600
# Last successful ccy -> USD rate, kept past cache expiry for provider outages.
_LAST_GOOD_USD_FX: dict[str, float] = {}


def _positive_finite(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def _normalize_dividend_row(
    *,
    ticker,
    name,
    shares,
    currency,
    dividend_rate,
    provider_yield,
    price,
    ex_date,
    pay_date,
    as_of,
):
    rate = _positive_finite(dividend_rate)
    quoted_yield = _positive_finite(provider_yield)
    market_price = _positive_finite(price)
    warnings = []

    if (
        ex_date
        and pay_date
        and date.fromisoformat(pay_date) < date.fromisoformat(ex_date)
    ):
        pay_date = None
        date_status = "inconsistent"
        warnings.append("pay_date_before_ex_date")
    elif ex_date and pay_date:
        date_status = "complete"
    elif ex_date:
        date_status = "ex_date_only"
    elif pay_date:
        date_status = "pay_date_only"
    else:
        date_status = "unavailable"

    income_status = "estimated" if rate else "unavailable"
    implied_yield = rate / market_price * 100 if rate and market_price else None
    if rate is None and dividend_rate is not None:
        warnings.append("non_positive_rate")
    if implied_yield is not None and implied_yield > 35:
        income_status = "review"
        warnings.append("implausible_implied_yield")
    if implied_yield and quoted_yield:
        gap = abs(implied_yield - quoted_yield)
        if gap - 5 > 1e-9 and gap / min(implied_yield, quoted_yield) > 0.5:
            income_status = "review"
            warnings.append("provider_fields_disagree")

    annual_income = shares * rate if rate and income_status == "estimated" else None
    return {
        "ticker": ticker,
        "name": name,
        "shares": money.round_qty(float(shares)),
        "currency": currency,
        "dividend_rate": money.round_price(rate) if rate else None,
        "dividend_yield": round(quoted_yield, 2) if quoted_yield else None,
        "annual_income": money.round_money(annual_income) if annual_income is not None else None,
        "ex_date": ex_date,
        "pay_date": pay_date,
        "date_status": date_status,
        "income_status": income_status,
        "warnings": warnings,
        "source": "yahoo_finance",
        "as_of": as_of,
    }


def _usd_fx_clock() -> float:
    return time.monotonic()


def _live_to_usd(ccy: str) -> float:
    """Best-effort live conversion rate from `ccy` to USD.

    Order: fresh cache entry (10 min), direct `{ccy}USD=X` quote, last known
    good rate, pivot through CZK. Only when every source is missing does it
    return 1.0, and then it logs a warning and caches nothing so the next
    call retries. A silent 1.0 once made CZK dividends count as USD (~23x).
    """
    c = normalize_currency(ccy)
    if c == "USD":
        return 1.0
    base, divisor = subunit(c)
    if divisor != 1.0:
        # GBX pence: the pound rate / 100 (Yahoo's GBXUSD=X is per pound).
        return _live_to_usd(base) / divisor
    cached = _USD_FX_CACHE.get(c)
    if cached is not None and _usd_fx_clock() - cached[1] < _USD_FX_TTL_SECONDS:
        return cached[0]

    rate = None
    try:
        info = market_data.get_info(f"{c}USD=X")
        rate = _positive_finite(info.get("regularMarketPrice") or info.get("previousClose"))
    except Exception:
        rate = None

    if rate is None:
        rate = _LAST_GOOD_USD_FX.get(c)
        if rate is not None:
            logging.getLogger("portfyl.fx").warning(
                "No live %s→USD quote; using last known good rate %s", c, rate)
            # Short-lived, so the live quote is retried on the next lookup.
            _USD_FX_CACHE[c] = (rate, _usd_fx_clock() - _USD_FX_TTL_SECONDS + 60)
            return rate

    if rate is None:
        rate = _usd_rate_via_czk(c)
    if rate is None:
        logging.getLogger("portfyl.fx").warning(
            "No %s→USD rate available (live quote, last-known-good and CZK pivot "
            "all missing); falling back to 1.0", c)
        return 1.0

    _LAST_GOOD_USD_FX[c] = rate
    _USD_FX_CACHE[c] = (rate, _usd_fx_clock())
    return rate


def _usd_rate_via_czk(c: str) -> float | None:
    """ccy→USD as (ccy→CZK) / (USD→CZK); None unless both legs are real rates."""
    legs: dict[str, float] = {}
    ccy_czk = _live_fx_to_czk(c, legs)
    usd_czk = _live_fx_to_czk("USD", legs)
    # _live_fx_to_czk answers 1.0 for "no rate at all" without caching it, so a
    # leg counts only when it landed in `legs` (CZK itself is genuinely 1.0).
    if c != "CZK" and c not in legs:
        return None
    if "USD" not in legs:
        return None
    return _positive_finite(ccy_czk / usd_czk)


@router.get("/dividends")
@_accepts_direct_portfolio
def get_dividends(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    transactions = _scope_txns(db, scope).all()
    if not transactions:
        return []

    active = _build_holdings(transactions)
    infos = market_data.get_infos(list(active.keys()))
    as_of = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    result = []
    # Payers whose quote carries no pay date fall back to .calendar: one
    # parallel, cached batch instead of one Yahoo call per ticker.
    calendars = market_data.ticker_attrs(
        [
            yf_symbol(ticker) for ticker in active
            if not _ts_to_date_str((infos.get(ticker) or {}).get("dividendDate"))
            and (
                (infos.get(ticker) or {}).get("dividendRate")
                or (infos.get(ticker) or {}).get("trailingAnnualDividendRate")
                or (infos.get(ticker) or {}).get("dividendYield")
            )
        ],
        "calendar",
    )

    for ticker in active:
        try:
            info = infos.get(ticker) or {}
            name = info.get("shortName") or info.get("longName") or ticker
            div_rate = info.get("dividendRate") or info.get("trailingAnnualDividendRate")
            div_yield = info.get("dividendYield")
            currency = info.get("currency", "USD")
            shares = active[ticker]["shares"]

            ex_date = _ts_to_date_str(info.get("exDividendDate"))
            pay_date = _ts_to_date_str(info.get("dividendDate"))
            if not pay_date:
                pay_date = _pay_date_from_calendar(calendars.get(yf_symbol(ticker)))

            row = _normalize_dividend_row(
                ticker=ticker,
                name=name,
                shares=shares,
                currency=currency,
                dividend_rate=div_rate,
                provider_yield=div_yield,
                price=info.get("currentPrice") or info.get("regularMarketPrice"),
                ex_date=ex_date,
                pay_date=pay_date,
                as_of=as_of,
            )
            # Not paying a dividend now (missing, zero or negative rate and
            # yield): keep it out of the dividend section entirely.
            if row["dividend_rate"] is None and row["dividend_yield"] is None:
                continue

            result.append(row)
        except Exception:
            continue

    def sort_key(r):
        if r["pay_date"]:
            return (0, r["pay_date"])
        if r["ex_date"]:
            return (1, r["ex_date"])
        return (2, r["ticker"])

    return sorted(result, key=sort_key)


def _outlook_window(today: date) -> list[tuple[int, int]]:
    """The 12 (year, month) pairs from the current month onward."""
    return [
        ((today.year * 12 + today.month - 1 + i) // 12, (today.month - 1 + i) % 12 + 1)
        for i in range(12)
    ]


# An ex-date and a pay date further apart than this belong to different payments.
_MAX_PAY_LAG_DAYS = 60


def _ex_to_pay_lag(info: dict, ex_dates: list[date], paid_dates: list[date]) -> int:
    """Typical days between a ticker's ex-dividend date and its payment.

    yfinance dates the dividend history by ex-date, while announcements and
    broker credits carry the pay date (MSFT: ex ~20 Nov, paid ~10 Dec), so
    history has to be shifted before it can be compared with either. The
    provider's own ex/pay pair wins, then the user's credited dividends
    matched to the ex-date before them; 0 when neither says anything.
    """
    ex = _ts_to_date_str(info.get("exDividendDate"))
    pay = _ts_to_date_str(info.get("dividendDate"))
    if ex and pay:
        gap = (date.fromisoformat(pay) - date.fromisoformat(ex)).days
        if 0 <= gap <= _MAX_PAY_LAG_DAYS:
            return gap
    samples = []
    for paid in paid_dates:
        prior = [e for e in ex_dates if e <= paid and (paid - e).days <= _MAX_PAY_LAG_DAYS]
        if prior:
            samples.append((paid - max(prior)).days)
    return sorted(samples)[len(samples) // 2] if samples else 0


def _announced_payment(info: dict, today: date, lag_days: int) -> date | None:
    """Pay date of a dividend the provider already has dated in the future.

    Yahoo's dividendDate / exDividendDate hold the most recent *or* announced
    payment, so a date that is still ahead of today means it is announced.
    The pay date wins; the ex-date plus the pay lag stands in when no pay
    date is ahead.
    """
    pay = _ts_to_date_str(info.get("dividendDate"))
    if pay and pay >= today.isoformat():
        return date.fromisoformat(pay)
    ex = _ts_to_date_str(info.get("exDividendDate"))
    if ex and ex >= today.isoformat():
        return date.fromisoformat(ex) + timedelta(days=lag_days)
    return None


def _project_payments(
    history: list[tuple[date, float]],
    window: list[tuple[int, int]],
    *,
    lag_days: int,
    announced: date | None,
    paid_dates: list[date],
) -> list[dict]:
    """One ticker's expected payments inside the outlook window.

    Each historical payment (ex-date, per-share amount) moves to its pay date
    and then to the same month of the window. Payments are matched by date
    with a tolerance of half the ticker's usual spacing, never by calendar
    month, so one payment can't show up twice when it straddles a month
    boundary (MSFT: forecast in November from the ex-date, announced for
    December). Within that tolerance a credited dividend beats an announced
    one, which beats a forecast; forecasts that close together are one
    payment and are averaged.

    Returns ``{"date", "per_share", "status"}`` dicts sorted by date, status
    ``"confirmed"`` or ``"forecasted"``.
    """
    if not history:
        return []
    history = sorted(history)
    gaps = sorted(
        (b - a).days for (a, _), (b, _) in zip(history, history[1:]) if (b - a).days >= 5
    )
    cadence = gaps[len(gaps) // 2] if gaps else 365
    tolerance = min(_MAX_PAY_LAG_DAYS, max(10, cadence // 2))

    slot_year = {m: y for y, m in window}
    projected = []
    for ex, per_share in history:
        pay = ex + timedelta(days=lag_days)
        y = slot_year[pay.month]
        projected.append((date(y, pay.month, min(pay.day, monthrange(y, pay.month)[1])), per_share))
    projected.sort()

    clusters: list[list[tuple[date, float]]] = []
    for item in projected:
        if clusters and (item[0] - clusters[-1][0][0]).days <= tolerance:
            clusters[-1].append(item)
        else:
            clusters.append([item])
    events = []
    for cluster in clusters:
        mid = sum(d.toordinal() for d, _ in cluster) / len(cluster)
        events.append({
            "date": date.fromordinal(round(mid)),
            "per_share": sum(v for _, v in cluster) / len(cluster),
            "status": "forecasted",
        })

    def near_credit(day: date) -> bool:
        return any(abs((day - p).days) <= tolerance for p in paid_dates)

    events = [e for e in events if not near_credit(e["date"])]

    if announced and (announced.year, announced.month) in window and not near_credit(announced):
        nearest = min(events, key=lambda e: abs((e["date"] - announced).days), default=None)
        if nearest and abs((nearest["date"] - announced).days) <= tolerance:
            events.remove(nearest)
        events.append({"date": announced, "per_share": history[-1][1], "status": "confirmed"})

    return sorted(events, key=lambda e: e["date"])


def _build_outlook(window: list[tuple[int, int]], entries: dict[tuple[int, int], list[dict]]) -> dict:
    """Shape per-month outlook entries into confirmed / forecasted subtotals."""
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    months = []
    for y, m in window:
        rows = sorted(entries.get((y, m), []), key=lambda e: -e["amount"])
        months.append({
            "month": names[m - 1],
            "year": y,
            "confirmed": money.round_money(sum(e["amount"] for e in rows if e["status"] == "confirmed")),
            "forecasted": money.round_money(sum(e["amount"] for e in rows if e["status"] == "forecasted")),
            "entries": rows,
        })
    return {
        "months": months,
        "total_confirmed": money.round_money(sum(r["confirmed"] for r in months)),
        "total_forecasted": money.round_money(sum(r["forecasted"] for r in months)),
    }


@router.get("/dividends/forecast", dependencies=[Depends(require_capability("dividend_analysis"))])
@_accepts_direct_portfolio
def get_dividend_forecast(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    """Monthly paid (actual) and estimated (projected) dividends for the current
    calendar year, summed across the active portfolio and converted to USD.

    Estimation: for each held ticker we take its trailing ~13 months of
    dividend history from yfinance, shift each payment from its ex-date to its
    pay date and project it a year forward (see `_project_payments`), scaled
    by the user's current share count.

    `outlook` adds a rolling 12 months starting this month: payments the
    provider has already dated are "confirmed", the rest "forecasted". The
    calendar-year `months` show the same upcoming payments as "estimated".
    """
    transactions = _scope_txns(db, scope).all()
    year = datetime.now().year
    today = datetime.now().date()
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    window = _outlook_window(today)

    if not transactions:
        return {
            "year": year,
            "currency": "USD",
            "months": [
                {"month": m, "paid": 0.0, "estimated": 0.0, "entries": []}
                for m in month_names
            ],
            "total_paid": 0.0,
            "total_paid_all_time": 0.0,
            "total_estimated": 0.0,
            "outlook": _build_outlook(window, {}),
        }

    paid_by_month = [0.0] * 12
    estimated_by_month = [0.0] * 12
    # entries_by_month[i] = list of {ticker, name, amount, status}
    entries_by_month: list[list[dict]] = [[] for _ in range(12)]
    outlook_entries: dict[tuple[int, int], list[dict]] = {}

    # 1. Actual paid dividends (real transactions in current year), aggregated
    #    per (ticker, month) so multiple lots collapse into one entry. Every
    #    credit date, any year, is kept to cancel the projection it fulfils,
    #    and every credit counts towards the all-time total.
    paid_dates: dict[str, list[date]] = {}
    paid_agg: dict[tuple[str, int], float] = {}
    paid_names: dict[str, str] = {}
    paid_all_time = 0.0
    for txn in transactions:
        if txn.type != "dividend" or not txn.date:
            continue
        paid_dates.setdefault(txn.ticker, []).append(txn.date)
        paid_ccy, paid_amount = signed_cash(txn)
        amt_usd = paid_amount * _live_to_usd(paid_ccy)
        paid_all_time += amt_usd
        if txn.date.year != year:
            continue
        m_idx = txn.date.month - 1
        paid_by_month[m_idx] += amt_usd
        key = (txn.ticker, txn.date.month)
        paid_agg[key] = paid_agg.get(key, 0.0) + amt_usd
        if txn.name and txn.ticker not in paid_names:
            paid_names[txn.ticker] = txn.name

    for (ticker, month), amount in paid_agg.items():
        entries_by_month[month - 1].append({
            "ticker": ticker,
            "name": paid_names.get(ticker, ticker),
            "amount": money.round_money(amount),
            "status": "paid",
        })

    # 2. Upcoming dividends per held ticker, projected from yfinance history:
    #    in the rolling 12-month outlook an announced payment is "confirmed"
    #    (sized like the latest one) and the rest "forecasted"; the same
    #    events within this calendar year feed the "estimated" chart.
    active = _build_holdings(transactions)
    market_data.get_infos(list(active.keys()))  # warm cache concurrently/bounded
    histories = market_data.ticker_attrs([yf_symbol(t) for t in active], "dividends")
    for ticker, data in active.items():
        shares = data.get("shares", 0.0)
        if shares <= 0:
            continue
        try:
            info = market_data.get_info(ticker) or {}
            ccy = info.get("currency", "USD")
            display_name = info.get("shortName") or info.get("longName") or ticker

            div_history = histories.get(yf_symbol(ticker))
            if div_history is None or div_history.empty:
                continue

            cutoff = pd.Timestamp(today) - pd.Timedelta(days=400)
            try:
                idx = div_history.index
                if getattr(idx, "tz", None) is not None:
                    div_history = div_history.copy()
                    div_history.index = idx.tz_localize(None)
            except Exception:
                pass
            recent = div_history[div_history.index >= cutoff]
            if recent.empty:
                continue

            credited = paid_dates.get(ticker, [])
            lag = _ex_to_pay_lag(info, [ts.date() for ts in div_history.index], credited)
            events = _project_payments(
                [(ts.date(), float(amount)) for ts, amount in recent.items()],
                window,
                lag_days=lag,
                announced=_announced_payment(info, today, lag),
                paid_dates=credited,
            )

            # LSE quotes (and their dividends) are in pence, not pounds.
            usd_rate = _live_to_usd("GBP" if ccy == "GBp" else ccy) / (100.0 if ccy == "GBp" else 1.0)
            for event in events:
                amount = shares * event["per_share"] * usd_rate
                if amount <= 0:
                    continue
                ym = (event["date"].year, event["date"].month)
                outlook_entries.setdefault(ym, []).append({
                    "ticker": ticker,
                    "name": display_name,
                    "amount": money.round_money(amount),
                    "status": event["status"],
                })
                if ym[0] == year:
                    estimated_by_month[ym[1] - 1] += amount
                    entries_by_month[ym[1] - 1].append({
                        "ticker": ticker,
                        "name": display_name,
                        "amount": money.round_money(amount),
                        "status": "estimated",
                    })
        except Exception:
            continue

    months = [
        {
            "month": month_names[i],
            "paid": money.round_money(paid_by_month[i]),
            "estimated": money.round_money(estimated_by_month[i]),
            "entries": sorted(entries_by_month[i], key=lambda e: -e["amount"]),
        }
        for i in range(12)
    ]

    return {
        "year": year,
        "currency": "USD",
        "months": months,
        "total_paid": money.round_money(sum(paid_by_month)),
        "total_paid_all_time": money.round_money(paid_all_time),
        "total_estimated": money.round_money(sum(estimated_by_month)),
        "outlook": _build_outlook(window, outlook_entries),
    }


# A payer keeps paying at least yearly; the slack covers a late annual payment.
_CURRENT_PAYER_WINDOW_DAYS = 400


def _is_current_payer(growth: dict, today: date | None = None) -> bool:
    """True when the ticker paid a positive dividend within the last ~13 months.

    Dividend history alone is not enough: a company that stopped paying years
    ago still has a history, but must not show up as a dividend holding.
    """
    cutoff = ((today or date.today()) - timedelta(days=_CURRENT_PAYER_WINDOW_DAYS)).isoformat()
    return any(
        p.get("amount", 0) > 0 and p.get("ex_date", "") >= cutoff
        for p in growth.get("payments") or []
    )


@router.get("/dividends/growth", dependencies=[Depends(require_capability("dividend_analysis"))])
@_accepts_direct_portfolio
def get_dividend_growth(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    """Per-holding dividend-growth stats (streak / CAGR / YoY / payout) for the
    active portfolio. Only dividend-paying holdings are returned."""
    from dividend_growth import compute_dividend_growth

    transactions = _scope_txns(db, scope).order_by(Transaction.date).all()
    if not transactions:
        return []

    active = _build_holdings(transactions)
    # First-wins: earliest non-null name per ticker (buy rows carry real names;
    # later dividend rows from API syncs carry name=ticker and must not overwrite).
    names: dict[str, str] = {}
    for t in transactions:
        if t.ticker and t.ticker not in names and t.name:
            names[t.ticker] = t.name

    rows = []
    for ticker in sorted(active.keys()):
        g = compute_dividend_growth(ticker)
        if not _is_current_payer(g):
            continue  # never paid, or stopped paying — skip
        rows.append({
            "ticker": ticker,
            "name": names.get(ticker, ticker),
            "streak_years": g["streak_years"],
            "cagr_pct": g["cagr_pct"],
            "cagr_years_used": g["cagr_years_used"],
            "yoy_pct": g["yoy_pct"],
            "payout_ratio_pct": g["payout_ratio_pct"],
        })
    return rows


def _xirr(flows: list[tuple], guess: float = 0.1) -> float | None:
    """Annualised internal rate of return, or ``None`` when it cannot be computed.

    ``None`` (not 0.0) means "no answer": fewer than two flows, no sign change,
    or no root in the search range. A real 0 % return is a legitimate result.
    """
    if not flows or len(flows) < 2:
        return None
    flows = sorted(flows, key=lambda x: x[0])
    has_pos = any(a > 0 for _, a in flows)
    has_neg = any(a < 0 for _, a in flows)
    if not (has_pos and has_neg):
        return None

    d0 = flows[0][0]
    times = [(d - d0).days / 365.0 for d, _ in flows]
    amounts = [float(a) for _, a in flows]

    def npv(r: float) -> float:
        return sum(a / (1 + r) ** t for a, t in zip(amounts, times))

    def dnpv(r: float) -> float:
        return sum(-a * t / (1 + r) ** (t + 1) for a, t in zip(amounts, times))

    r = guess
    for _ in range(60):
        try:
            f = npv(r)
            if abs(f) < 1e-9:
                return r
            df = dnpv(r)
            if df == 0:
                break
            r_new = r - f / df
            if r_new <= -0.999:
                r_new = -0.99
            if abs(r_new - r) < 1e-8:
                return r_new
            r = r_new
        except (ZeroDivisionError, OverflowError):
            break

    lo, hi = -0.999, 10.0
    try:
        f_lo = npv(lo)
        f_hi = npv(hi)
        if f_lo * f_hi > 0:
            return None
        for _ in range(200):
            mid = (lo + hi) / 2
            f_mid = npv(mid)
            if abs(f_mid) < 1e-9:
                return mid
            if f_lo * f_mid < 0:
                hi = mid
                f_hi = f_mid
            else:
                lo = mid
                f_lo = f_mid
        return (lo + hi) / 2
    except Exception:
        return None


def _resolve_start_date(period: str, first_txn_date) -> datetime:
    from datetime import date, timedelta
    today = date.today()
    mapping = {
        "7d": today - timedelta(days=7),
        "mtd": today.replace(day=1),
        "1m": today - timedelta(days=30),
        "3m": today - timedelta(days=90),
        "ytd": today.replace(month=1, day=1),
        "1y": today - timedelta(days=365),
        "all": first_txn_date,
    }
    calculated = mapping.get(period.lower(), first_txn_date)
    return max(calculated, first_txn_date)


def _period_mwrr_series(values: pd.Series, flows: pd.Series) -> list[float | None]:
    """Money-weighted return from the window start to every row, not annualised.

    ``values`` is the daily portfolio value (first row = window start, time 0),
    ``flows`` the external flows on the same dates (deposit +, withdrawal -; the
    flow on the first row is already inside ``V0`` and ignored). For the row on
    day ``d`` the return ``R`` solves, with ``tau_i = (t_i - start) / (d - start)``:

        V0 * (1 + R) + sum_i C_i * (1 + R) ** (1 - tau_i) = V_d

    i.e. the IRR rescaled to the window length. Newton starts from the Modified
    Dietz estimate and falls back to it when it does not converge. Percent,
    2 decimals; ``None`` when no capital was at work; first row is ``0.0``.
    Pure and vectorised (rows are processed in chunks).
    """
    n = len(values)
    out: list[float | None] = [None] * n
    if n == 0:
        return out
    out[0] = 0.0
    if n == 1:
        return out

    idx = pd.DatetimeIndex(values.index).normalize()
    v = np.array(values, dtype=float)
    c = np.array(flows.reindex(values.index).fillna(0.0), dtype=float)
    c[0] = 0.0  # the start-day flow is already inside V0
    days = np.asarray((idx - idx[0]).days, dtype=float)
    v0 = v[0]

    cum_c = np.cumsum(c)
    cum_ct = np.cumsum(c * days)
    T = days[1:]
    vd = v[1:]
    pnl = vd - v0 - cum_c[1:]
    with np.errstate(divide="ignore", invalid="ignore"):
        denom = v0 + (T * cum_c[1:] - cum_ct[1:]) / T  # V0 + sum C_i*(1 - tau_i)
        r0 = pnl / denom
    usable = (T > 0) & (denom > 0) & np.isfinite(r0)

    flow_pos = np.flatnonzero(c)
    result = np.where(usable, r0, np.nan)
    if flow_pos.size and usable.any():
        fc = c[flow_pos]
        ft = days[flow_pos]
        rows = np.flatnonzero(usable)
        chunk = 512
        for lo in range(0, rows.size, chunk):
            sel = rows[lo:lo + chunk]
            row_pos = sel + 1  # position in the full series
            Tm = T[sel][:, None]
            valid = flow_pos[None, :] <= row_pos[:, None]
            w = np.where(valid, fc[None, :], 0.0)
            a = 1.0 - np.minimum(ft[None, :] / Tm, 1.0)  # 1 - tau_i
            scale = abs(v0) + np.abs(w).sum(axis=1) + np.abs(vd[sel])
            x = 1.0 + r0[sel]
            ok = np.isfinite(x) & (x > 0)
            x = np.where(ok, x, 1.0)
            done = np.zeros(sel.size, dtype=bool)
            for _ in range(25):
                with np.errstate(all="ignore"):
                    pw = np.exp(a * np.log(x)[:, None])
                    f = v0 * x + (w * pw).sum(axis=1) - vd[sel]
                    done = np.abs(f) <= 1e-10 * scale
                    if done.all():
                        break
                    df = v0 + (w * a * pw).sum(axis=1) / x
                    x_new = x - f / df
                bad = ~np.isfinite(x_new) | (x_new <= 0)
                ok &= ~bad
                x = np.where(done | bad, x, x_new)
            converged = ok & done
            result[sel] = np.where(converged, x - 1.0, result[sel])

    for k in range(n - 1):
        r = result[k]
        if np.isfinite(r):
            out[k + 1] = round(float(r) * 100.0, 2)
    return out


@router.get("/performance")
@_accepts_direct_portfolio
def get_performance(
    currency: str = "USD",
    period: str = "all",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    transactions = _scope_txns(db, scope).order_by(Transaction.date).all()
    if not transactions:
        return []
    # Imported full-history portfolios contain their actual cash ledger. Reuse
    # the analytics engine so this chart and risk metrics share one definition:
    # V = positions + cash in every currency; C = external flows only.
    # Every portfolio's V and C are built on its own and summed by date
    # (`_build_scope_value_cashflow_series`); one portfolio gives its own series.
    from routers.analytics import (
        _build_scope_value_cashflow_series,
        _modified_dietz_daily_returns,
        _resolve_window,
    )

    _, window_start = _resolve_window(transactions, period)
    lifetime_start = transactions[0].date - timedelta(days=5)
    V, C, _ = _build_scope_value_cashflow_series(
        transactions, lifetime_start, display_currency=currency
    )
    if V is None or V.empty:
        return []

    def metrics_from(start, with_mwrr: bool = False) -> list[dict]:
        mask = V.index >= pd.Timestamp(start)
        values = V.loc[mask]
        if values.empty:
            return []
        flows = C.reindex(values.index).fillna(0.0)
        mwrr = _period_mwrr_series(values, flows) if with_mwrr else None
        daily_returns = _modified_dietz_daily_returns(V, C, start)
        baseline = float(values.iloc[0])
        cumulative_external = 0.0
        cumulative_twr = 1.0
        rows: list[dict] = []
        for i, (date_idx, value) in enumerate(values.items()):
            if i > 0:
                cumulative_external += float(flows.loc[date_idx])
                if date_idx in daily_returns.index:
                    cumulative_twr *= 1.0 + float(daily_returns.loc[date_idx])
            pnl = float(value) - baseline - cumulative_external
            rows.append({
                "date": str(date_idx.date()),
                "value": money.round_money(float(value)),
                "invested": money.round_money(baseline + cumulative_external),
                "pnl": money.round_money(pnl),
                "pnl_pct": round((cumulative_twr - 1.0) * 100.0, 2),
            })
            if mwrr is not None:
                rows[-1]["pnl_mwrr"] = mwrr[i]
        return rows

    result = metrics_from(window_start, with_mwrr=True)
    lifetime = {
        row["date"]: row for row in metrics_from(transactions[0].date)
    }
    for row in result:
        total = lifetime.get(row["date"], row)
        row["total_pnl"] = total["pnl"]
        row["total_pnl_pct"] = total["pnl_pct"]

    return result


@router.get("/earnings", dependencies=[Depends(require_capability("standard_research"))])
@_accepts_direct_portfolio
def get_earnings(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    transactions = _scope_txns(db, scope).all()
    if not transactions:
        return []

    active = _build_holdings(transactions)
    if not active:
        return []

    cet = pytz.timezone("Europe/Prague")
    now_cet = pd.Timestamp.now(tz=cet)
    result = []
    earnings_dates = market_data.ticker_attrs([yf_symbol(t) for t in active], "earnings_dates")

    for ticker in active:
        try:
            ed = earnings_dates.get(yf_symbol(ticker))
            if ed is None or ed.empty:
                continue
            upcoming = ed[ed.index >= now_cet.tz_convert(ed.index.tz)]
            if upcoming.empty:
                continue
            next_dt = upcoming.index.min()
            cet_dt = next_dt.tz_convert(cet)

            name = market_data.get_info(ticker).get("shortName") or ticker

            eps_est = upcoming.loc[next_dt, "EPS Estimate"]
            result.append({
                "ticker": ticker,
                "name": name,
                "datetime_cet": cet_dt.isoformat(),
                "date": f"{cet_dt.day}.{cet_dt.month}.",
                "time": cet_dt.strftime("%H:%M"),
                "eps_estimate": round(float(eps_est), 2) if pd.notna(eps_est) else None,
            })
        except Exception:
            continue

    return sorted(result, key=lambda r: r["datetime_cet"])


def aggregate_day_change(rows):
    """Pure: sum per-holding day P&L and the prior day's value, both in the
    display currency (each row carries its own fx multiplier)."""
    change = 0.0
    prev_value = 0.0
    for r in rows:
        shares, start, end, fx = r["shares"], r["start"], r["end"], r["fx"]
        change += shares * (end - start) * fx
        prev_value += shares * start * fx
    return change, prev_value


def _close_columns(raw, tickers) -> pd.DataFrame:
    """The Close prices of a yfinance download as a DataFrame with one column
    per ticker. yfinance 1.x returns (Price, Ticker) MultiIndex columns even
    for a single ticker, older versions returned flat columns for it; both
    shapes (and several tickers) end up as plain ticker columns here. An
    unrecognised shape gives an empty frame, never an exception."""
    if raw is None or raw.empty:
        return pd.DataFrame()
    if isinstance(raw.columns, pd.MultiIndex):
        if "Close" not in raw.columns.get_level_values(0):
            return pd.DataFrame()
        closes = raw["Close"]
    elif len(tickers) == 1:
        if "Close" not in raw.columns:
            return pd.DataFrame()
        closes = raw[["Close"]]
    else:
        # Several tickers with flat columns (legacy): already ticker columns.
        return raw["Close"] if "Close" in raw.columns else raw
    if isinstance(closes, pd.Series):
        closes = closes.to_frame(name=tickers[0] if len(tickers) == 1 else closes.name)
    elif len(tickers) == 1 and len(closes.columns) == 1 and closes.columns[0] != tickers[0]:
        closes = closes.rename(columns={closes.columns[0]: tickers[0]})
    return closes


def _two_day_closes(tickers):
    """{ticker: (start_close, end_close)} from a 2-day window. Never raises."""
    if not tickers:
        return {}
    try:
        raw = market_data.download(tickers, period="2d", auto_adjust=True, progress=False)
        if raw is None or raw.empty:
            return {}
        closes = _close_columns(raw, tickers).ffill().dropna(how="all")
        out = {}
        for ticker in tickers:
            if ticker not in closes.columns:
                continue
            try:
                col = closes[ticker].dropna()
                if len(col) < 2:
                    continue
                out[ticker] = (float(col.iloc[0]), float(col.iloc[-1]))
            except (TypeError, ValueError, AttributeError):
                continue
        return out
    except Exception:
        return {}


def _rank_movers(results: list[dict]) -> dict:
    """Top-5 gainers/losers ranked over the WHOLE holdings list, both by
    percentage move and by money move.

    The money ranking uses ``period_pnl_czk`` so positions quoted in different
    currencies compare fairly; the %/$ toggle on the dashboard picks one of
    the two rankings instead of re-sorting the five rows it already has.

    A holding only counts as a gainer when it actually rose and as a loser
    when it actually fell: with three green stocks the gainers list has three
    rows, not three plus two red ones padding it out to five.
    """
    def top(key):
        ordered = sorted(results, key=lambda x: x[key], reverse=True)
        gainers = [r for r in ordered if r[key] > 0][:5]
        losers = [r for r in reversed(ordered) if r[key] < 0][:5]
        return gainers, losers

    gainers, losers = top("change_pct")
    value_gainers, value_losers = top("period_pnl_czk")
    return {
        "gainers": gainers,
        "losers": losers,
        "value_gainers": value_gainers,
        "value_losers": value_losers,
    }


_EMPTY_MOVERS = {"gainers": [], "losers": [], "value_gainers": [], "value_losers": []}


@router.get("/movers", dependencies=[Depends(require_capability("standard_research"))])
@_accepts_direct_portfolio
def get_movers(
    period: str = "1d",
    currency: str = "USD",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    # `currency` is the display currency: each row also carries its money move
    # converted into it (period_pnl_display). Ranking stays on CZK.
    display_ccy = (currency or "USD").upper()
    transactions = _scope_txns(db, scope).all()
    if not transactions:
        return dict(_EMPTY_MOVERS)

    active = _build_holdings(transactions)
    if not active:
        return dict(_EMPTY_MOVERS)

    tickers = list(active.keys())

    if period.lower() == "1d":
        closes_map = _two_day_closes(tickers)
    else:
        period_map = {"1w": "7d", "1m": "1mo"}
        yf_period = period_map.get(period.lower(), "2d")
        try:
            raw = market_data.download(tickers, period=yf_period, auto_adjust=True, progress=False)
            if raw.empty:
                return dict(_EMPTY_MOVERS)
            closes = _close_columns(raw, tickers).ffill().dropna(how="all")
            if len(closes) < 2:
                return dict(_EMPTY_MOVERS)
            closes_map = {}
            for ticker in tickers:
                if ticker not in closes.columns:
                    continue
                col = closes[ticker].dropna()
                if len(col) < 2:
                    continue
                closes_map[ticker] = (float(col.iloc[0]), float(col.iloc[-1]))
        except Exception:
            return dict(_EMPTY_MOVERS)

    if not closes_map:
        return dict(_EMPTY_MOVERS)

    fx_cache: dict = {}
    disp_rate = 1.0 if display_ccy == "CZK" else _live_fx_to_czk(display_ccy, fx_cache)
    results = []
    for ticker in tickers:
        if ticker not in closes_map:
            continue
        start_price, end_price = closes_map[ticker]
        if start_price <= 0:
            continue
        change_pct = round(((end_price - start_price) / start_price) * 100, 2)
        price, name, quote_ccy = _fetch_price_and_info(ticker)
        shares = active[ticker]["shares"]
        period_pnl = shares * (end_price - start_price)
        pnl_czk = period_pnl * _live_fx_to_czk(quote_ccy, fx_cache)
        results.append({
            "ticker": ticker,
            "name": name,
            "current_price": money.round_money(end_price),
            "change_pct": change_pct,
            "period_pnl": money.round_money(period_pnl),
            "period_pnl_czk": money.round_money(pnl_czk),
            "period_pnl_display": money.round_money(pnl_czk / disp_rate) if disp_rate else None,
            "display_currency": display_ccy,
            "currency": quote_ccy,
        })

    return _rank_movers(results)


@router.get("/heatmap", dependencies=[Depends(require_capability("standard_research"))])
@_accepts_direct_portfolio
def get_heatmap(
    period: str = "1d",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    transactions = _scope_txns(db, scope).all()
    if not transactions:
        return []

    active = _build_holdings(transactions)
    if not active:
        return []

    tickers = list(active.keys())
    # Resolve broker symbols to Yahoo-recognised ones (same map the rest of the
    # app uses) so a held stock Yahoo only carries under an alternate listing
    # still shows up instead of being silently dropped below.
    yf_map = {t: yf_symbol(t) for t in tickers}
    yf_tickers = list(dict.fromkeys(yf_map.values()))
    p = period.lower()
    period_map = {
        "1d": "2d", "1w": "7d", "1m": "1mo",
        "3m": "3mo", "1y": "1y", "5y": "5y",
    }

    from datetime import date
    today = date.today()
    start_date = None
    if p == "mtd":
        start_date = today.replace(day=1)
    elif p == "ytd":
        start_date = today.replace(month=1, day=1)

    try:
        if start_date is not None:
            raw = market_data.download(yf_tickers, start=start_date.strftime("%Y-%m-%d"),
                              auto_adjust=True, progress=False)
        else:
            yf_period = period_map.get(p, "2d")
            raw = market_data.download(yf_tickers, period=yf_period,
                              auto_adjust=True, progress=False)
        if raw.empty:
            return []
        closes = _close_columns(raw, yf_tickers)
    except Exception:
        return []

    closes = closes.ffill().dropna(how="all")
    if len(closes) < 2:
        return []

    total_value = 0.0
    holdings_data = []
    for ticker in tickers:
        ysym = yf_map[ticker]
        if ysym not in closes.columns:
            continue
        col = closes[ysym].dropna()
        if len(col) < 2:
            continue
        end_price = float(col.iloc[-1])
        start_price = float(col.iloc[0])
        shares = active[ticker]["shares"]
        value = shares * end_price
        change_pct = ((end_price - start_price) / start_price * 100) if start_price > 0 else 0
        total_value += value
        holdings_data.append({
            "ticker": ticker,
            "value": value,
            "change_pct": round(change_pct, 2),
        })

    for h in holdings_data:
        h["weight"] = round((h["value"] / total_value * 100) if total_value > 0 else 0, 2)
        del h["value"]

    return sorted(holdings_data, key=lambda x: -x["weight"])


BENCHMARK_TICKERS = {
    "sp500": "^GSPC",
    "nasdaq100": "^NDX",
    "dowjones": "^DJI",
    "stoxx50": "^STOXX50E",
    "bitcoin": "BTC-USD",
}


@router.get("/benchmarks")
@_accepts_direct_portfolio
def get_benchmarks(
    benchmarks: str = "",
    period: str = "all",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    if not benchmarks:
        return {}

    keys = [b.strip().lower() for b in benchmarks.split(",") if b.strip().lower() in BENCHMARK_TICKERS]
    if not keys:
        return {}

    transactions = _scope_txns(db, scope).order_by(Transaction.date).all()
    first_txn_date = transactions[0].date if transactions else datetime.now().date()
    start_date = _resolve_start_date(period, first_txn_date)
    first_date = start_date.strftime("%Y-%m-%d")

    result = {}
    for key in keys:
        ticker = BENCHMARK_TICKERS[key]
        try:
            raw = market_data.download(ticker, start=first_date, auto_adjust=True, progress=False)
            if raw.empty:
                continue
            close_col = raw["Close"]
            if hasattr(close_col, "squeeze"):
                close_col = close_col.squeeze()
            close_col = close_col.dropna()
            if close_col.empty:
                continue
            base = float(close_col.iloc[0])
            if base <= 0:
                continue
            data = []
            for idx, val in close_col.items():
                v = float(val)
                if pd.notna(v):
                    data.append({
                        "date": str(idx.date()) if hasattr(idx, "date") else str(idx),
                        "pct": round(((v - base) / base) * 100, 2),
                    })
            result[key] = data
        except Exception:
            continue

    return result


_insider_buys_cache: dict[tuple, tuple[float, list]] = {}
_INSIDER_BUYS_TTL = 1800  # 30 minutes


@router.get("/insider-buys", dependencies=[Depends(require_capability("advanced_research"))])
@_accepts_direct_portfolio
def get_insider_buys(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    """Insider buys in the last 12 months across all current holdings.
    Cached for 30 min to avoid hammering yfinance."""
    import time
    from datetime import timedelta
    from routers.market import _build_insider_transactions

    now = time.time()
    # Leads with (workspace_id, portfolio.public_id) rather than the internal
    # integer id: the SQLite owner importer preserves legacy row ids verbatim,
    # so two different workspaces' portfolios can share the same integer id.
    # A combined request keys on every portfolio it covers, so adding one
    # cannot serve the old answer.
    cache_key = tenant_cache_key(
        scope.workspace_id,
        scope.portfolios[0].public_id,
        *(p.public_id for p in scope.portfolios[1:]),
    )
    cached = _insider_buys_cache.get(cache_key)
    if cached and now - cached[0] < _INSIDER_BUYS_TTL:
        return cached[1]

    transactions = _scope_txns(db, scope).all()
    if not transactions:
        return []

    all_data = _build_holdings(transactions, include_closed=False)
    active_tickers = [t for t, d in all_data.items() if d["shares"] > 0.0001]

    cutoff = datetime.now() - timedelta(days=365)
    results = []
    prices: dict[str, float] = {}
    # One parallel batch each instead of two Yahoo calls per ticker in turn;
    # the quotes come from the bounded cache the summary already filled.
    infos = market_data.get_infos(active_tickers)
    insider_frames = market_data.ticker_attrs(active_tickers, "insider_transactions")

    for ticker in active_tickers:
        try:
            info = infos.get(ticker) or {}
            ticker_ccy = info.get("currency", "USD")
            current_price = info.get("currentPrice") or info.get("regularMarketPrice")
            if current_price is not None:
                prices[ticker] = float(current_price)

            insider_txns = _build_insider_transactions(
                SimpleNamespace(insider_transactions=insider_frames.get(ticker)), limit=200,
            )
            for txn in insider_txns:
                if txn["side"] != "buy":
                    continue
                if not txn["date"]:
                    continue
                try:
                    txn_date = datetime.strptime(txn["date"], "%Y-%m-%d")
                except (ValueError, TypeError):
                    continue
                if txn_date < cutoff:
                    continue

                shares = txn["shares"]
                value = txn["value"]
                buy_price = None
                if shares and shares > 0 and value is not None:
                    buy_price = money.round_money(abs(value) / abs(shares))

                pnl = None
                pnl_pct = None
                cp = prices.get(ticker)
                if buy_price and buy_price > 0 and cp is not None and shares:
                    pnl = money.round_money((cp - buy_price) * abs(shares))
                    pnl_pct = round((cp / buy_price - 1) * 100, 2)

                results.append({
                    "ticker": ticker,
                    "insider": txn["insider"],
                    "position": txn["position"],
                    "shares": shares,
                    "value": value,
                    "buy_price": buy_price,
                    "current_price": cp,
                    "pnl": pnl,
                    "pnl_pct": pnl_pct,
                    "date": txn["date"],
                    # Insider filings are in the stock's native currency (USD for
                    # US listings), so the frontend must not stamp them with Kč.
                    "currency": ticker_ccy,
                })
        except Exception:
            continue

    results.sort(key=lambda r: r["date"] or "", reverse=True)
    _insider_buys_cache[cache_key] = (now, results)
    return results
