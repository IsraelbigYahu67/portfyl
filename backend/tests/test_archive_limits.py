import io
import zipfile

import pytest

from importers.archive_limits import ArchiveTooLargeError, check_xlsx_archive, looks_like_xlsx


def _zip(entries):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_small_archive_passes():
    check_xlsx_archive(_zip({"xl/workbook.xml": b"<workbook/>"}))


def test_total_uncompressed_size_is_capped():
    content = _zip({"xl/workbook.xml": b"<w/>", "xl/big.xml": b"a" * 5000})
    with pytest.raises(ArchiveTooLargeError):
        check_xlsx_archive(content, max_total=4096, max_ratio=10_000)


def test_compression_ratio_is_capped():
    content = _zip({"xl/worksheets/sheet1.xml": b"\0" * 1_000_000})
    with pytest.raises(ArchiveTooLargeError):
        check_xlsx_archive(content)


def test_entry_count_is_capped():
    content = _zip({f"xl/{i}.xml": b"x" for i in range(11)})
    with pytest.raises(ArchiveTooLargeError):
        check_xlsx_archive(content, max_entries=10)


def test_non_zip_raises_bad_zip_file():
    with pytest.raises(zipfile.BadZipFile):
        check_xlsx_archive(b"not a zip")


def test_looks_like_xlsx_reads_names_only():
    assert looks_like_xlsx(_zip({"xl/workbook.xml": b"<w/>"}))
    assert not looks_like_xlsx(_zip({"readme.txt": b"hi"}))
    assert not looks_like_xlsx(b"not a zip")
