"""CSV archive of the workspace export (a ZIP of one CSV file per table).

The JSON export (`workspace_export.build_workspace_export`) stays the complete,
versioned record. This turns the same allow-listed payload into spreadsheet
files for people who just want their trades in Excel. It reads only that
payload, so it can never expose a field the JSON export does not.

* a list of objects becomes `<name>.csv`; nested lists (watchlist items,
  benchmark components, billing subscriptions) become their own files;
* an object block (account, workspace, ...) becomes a one-row `<name>.csv`;
* empty tables are left out (there is nothing to put in a header);
* text cells that a spreadsheet would run as a formula are prefixed with `'`.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from typing import Any

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

_README = """Portfyl workspace export (CSV)

One file per table. The complete, versioned record is the JSON export; use that
one to keep a full copy. Dates are ISO 8601. Empty cells are unknown or not
applicable. Text that starts with = + - or @ is prefixed with an apostrophe so
a spreadsheet does not run it as a formula.
"""


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, str):
        return "'" + value if value.startswith(_FORMULA_PREFIXES) else value
    return str(value)


def _is_table(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(row, dict) for row in value)


def _singular(name: str) -> str:
    return name[:-1] if name.endswith("s") else name


def _write(files: dict[str, bytes], name: str, rows: list[dict[str, Any]]) -> None:
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    if not columns:
        return
    buffer = io.StringIO()
    # A byte-order mark makes Excel read the file as UTF-8.
    buffer.write("﻿")
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(columns)
    for row in rows:
        writer.writerow([_cell(row.get(column)) for column in columns])
    files[f"{name}.csv"] = buffer.getvalue().encode("utf-8")


def _split(name: str, rows: list[dict[str, Any]], files: dict[str, bytes], *, parent: str | None) -> None:
    """Write `rows`, moving nested lists of objects into their own files."""
    flat: list[dict[str, Any]] = []
    children: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        flat_row: dict[str, Any] = {}
        for key, value in row.items():
            if _is_table(value):
                children.setdefault(key, []).extend(value)
            elif isinstance(value, list) and not value:
                continue
            else:
                flat_row[key] = value
        flat.append(flat_row)
    _write(files, name, flat)
    for key, child_rows in children.items():
        prefix = _singular(name) if parent is None else name
        _split(f"{prefix}_{key}", child_rows, files, parent=name)


def build_csv_archive(payload: dict[str, Any]) -> bytes:
    files: dict[str, bytes] = {}
    for name, value in payload.items():
        if _is_table(value):
            _split(name, value, files, parent=None)
        elif isinstance(value, dict):
            nested = {key: item for key, item in value.items() if _is_table(item)}
            scalars = {
                key: item for key, item in value.items()
                if key not in nested and not (isinstance(item, list) and not item)
            }
            if scalars:
                _write(files, name, [scalars])
            for key, rows in nested.items():
                _split(f"{name}_{key}", rows, files, parent=name)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.txt", _README)
        for filename in sorted(files):
            archive.writestr(filename, files[filename])
    return out.getvalue()
