"""Zip-bomb guard for XLSX uploads.

Uploads are capped at 5 MiB, but a 5 MiB XLSX (a zip) can declare gigabytes
once unpacked, and openpyxl would inflate it. The zip directory is read
first: `zipfile` refuses to yield more bytes than an entry's declared
`file_size` (a size/CRC mismatch raises `BadZipFile`), so checking the
declared sizes is enough. Nothing here decompresses data.
"""
from __future__ import annotations

import io
import zipfile

MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
MAX_XLSX_ENTRIES = 1000
MAX_XLSX_RATIO = 200


class ArchiveTooLargeError(ValueError):
    """The archive declares too much data, too many entries or too tight a
    compression ratio to be a real spreadsheet."""


def check_xlsx_archive(
    content: bytes,
    *,
    max_total: int = MAX_XLSX_UNCOMPRESSED_BYTES,
    max_entries: int = MAX_XLSX_ENTRIES,
    max_ratio: int = MAX_XLSX_RATIO,
) -> None:
    """Raise `ArchiveTooLargeError` for a suspicious archive, `zipfile.BadZipFile`
    when `content` is not a zip at all."""
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        infos = archive.infolist()
    if len(infos) > max_entries:
        raise ArchiveTooLargeError(f"archive has {len(infos)} entries (limit {max_entries})")
    total = 0
    for info in infos:
        total += info.file_size
        if total > max_total:
            raise ArchiveTooLargeError(f"archive unpacks to more than {max_total} bytes")
        if info.file_size / max(info.compress_size, 1) > max_ratio:
            raise ArchiveTooLargeError(f"entry {info.filename!r} exceeds the compression ratio limit")


def looks_like_xlsx(content: bytes) -> bool:
    """True when the zip directory lists `xl/workbook.xml`. Reads names only."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            return "xl/workbook.xml" in archive.namelist()
    except zipfile.BadZipFile:
        return False
