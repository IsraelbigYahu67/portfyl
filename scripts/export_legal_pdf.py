#!/usr/bin/env python3
"""Export the Terms of Service as PDFs for the contract-confirmation e-mail.

Reads ``docs/legal/podminky-uzivani-cs.md`` and ``docs/legal/terms-of-service-en.md``,
turns them into simple HTML (a small converter of its own, no extra packages) and
prints them to PDF with the system Chrome or Edge (``--headless=new
--print-to-pdf``). Writes, for the version in ``backend/legal_acceptance.py``
(``LEGAL_TERMS_VERSION``):

    backend/legal_docs/portfyl-podminky-<version>-cs.pdf
    backend/legal_docs/portfyl-terms-<version>-en.pdf

``backend/billing_notices.py`` attaches these files, so run this script (and
commit the PDFs) whenever the Terms text or ``LEGAL_TERMS_VERSION`` changes.
The browser is looked for in the usual places or in the ``CHROME_PATH``
environment variable.

    python scripts/export_legal_pdf.py [--version 2026-12-19]
"""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "backend" / "legal_docs"

DOCUMENTS = (
    # (source markdown, output name pattern, html lang)
    (ROOT / "docs" / "legal" / "podminky-uzivani-cs.md", "portfyl-podminky-{version}-cs.pdf", "cs"),
    (ROOT / "docs" / "legal" / "terms-of-service-en.md", "portfyl-terms-{version}-en.pdf", "en"),
)

BROWSER_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)

CSS = """
@page { size: A4; margin: 20mm 18mm; }
body { font-family: "Segoe UI", Arial, Helvetica, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #222; }
h1 { font-size: 20pt; margin: 0 0 12pt; }
h2 { font-size: 14pt; margin: 18pt 0 6pt; page-break-after: avoid; }
h3 { font-size: 12pt; margin: 12pt 0 4pt; page-break-after: avoid; }
h4, h5, h6 { font-size: 11pt; margin: 10pt 0 4pt; page-break-after: avoid; }
p { margin: 0 0 8pt; }
ul, ol { margin: 0 0 8pt; padding-left: 18pt; }
li { margin: 0 0 3pt; }
blockquote { margin: 0 0 8pt; padding: 4pt 10pt; border-left: 3pt solid #bbb; color: #444; }
code { font-family: Consolas, monospace; font-size: 9.5pt; }
hr { border: 0; border-top: 1px solid #bbb; margin: 12pt 0; }
a { color: #1a4f8a; }
"""


def terms_version() -> str:
    """``LEGAL_TERMS_VERSION`` from backend/legal_acceptance.py (read as text, so
    the script needs none of the backend's packages)."""
    source = (ROOT / "backend" / "legal_acceptance.py").read_text(encoding="utf-8")
    match = re.search(r'^LEGAL_TERMS_VERSION\s*=\s*"([^"]+)"', source, re.MULTILINE)
    if not match:
        raise SystemExit("LEGAL_TERMS_VERSION not found in backend/legal_acceptance.py")
    return match.group(1)


# --- minimal Markdown -> HTML -------------------------------------------------


def inline(text: str) -> str:
    """Escape, then code spans, bold, italic and links."""
    text = html.escape(text, quote=False)
    codes: list[str] = []

    def keep_code(match: re.Match[str]) -> str:
        codes.append(f"<code>{match.group(1)}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep_code, text, flags=re.DOTALL)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text, flags=re.DOTALL)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text, flags=re.DOTALL)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def _paragraph(lines: list[str]) -> str:
    """One paragraph. The lines are joined first, so bold, italic and code spans
    that run over a line break still work; a trailing backslash is a line break."""
    parts = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.endswith("\\") and index < len(lines) - 1:
            parts.append(stripped[:-1].rstrip() + "\x01")
        else:
            parts.append(stripped.rstrip("\\").rstrip())
    return "<p>" + inline("\n".join(parts)).replace("\x01\n", "<br>\n").replace("\x01", "<br>") + "</p>"


_BULLET = re.compile(r"^(\s*)[-*]\s+(.*)$")
_NUMBERED = re.compile(r"^(\s*)\d+[.)]\s+(.*)$")


def markdown_to_html(markdown: str, *, lang: str) -> str:
    # The vault's "Related" section links notes of the architecture graph; it is
    # not part of the Terms.
    markdown = re.split(r"^## Related\s*$", markdown, maxsplit=1, flags=re.MULTILINE)[0]
    lines = markdown.splitlines()
    out: list[str] = []
    title = "Portfyl"
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            if level == 1 and title == "Portfyl":
                title = heading.group(2).strip()
            out.append(f"<h{level}>{inline(heading.group(2).strip())}</h{level}>")
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})\s*$", line):
            out.append("<hr>")
            i += 1
            continue
        if line.startswith(">"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i][1:].lstrip())
                i += 1
            out.append("<blockquote>" + _paragraph(block) + "</blockquote>")
            continue
        bullet, numbered = _BULLET.match(line), _NUMBERED.match(line)
        if bullet or numbered:
            tag = "ul" if bullet else "ol"
            pattern = _BULLET if bullet else _NUMBERED
            items: list[list[str]] = []
            while i < len(lines):
                current = lines[i]
                match = pattern.match(current)
                if match:
                    items.append([match.group(2)])
                    i += 1
                elif current.strip() and current.startswith((" ", "\t")) and items:
                    items[-1].append(current.strip())  # continuation of the item
                    i += 1
                else:
                    break
            rendered = "".join(f"<li>{_paragraph(item)[3:-4]}</li>" for item in items)
            out.append(f"<{tag}>{rendered}</{tag}>")
            continue
        block = []
        while i < len(lines) and lines[i].strip() and not _starts_block(lines[i]):
            block.append(lines[i])
            i += 1
        out.append(_paragraph(block))
    body = "\n".join(out)
    return (
        f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8">'
        f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body>\n{body}\n</body></html>"
    )


def _starts_block(line: str) -> bool:
    return bool(
        re.match(r"^#{1,6}\s", line)
        or line.startswith(">")
        or _BULLET.match(line)
        or _NUMBERED.match(line)
        or re.match(r"^(-{3,}|\*{3,}|_{3,})\s*$", line)
    )


# --- PDF ------------------------------------------------------------------------


def find_browser() -> str:
    configured = os.environ.get("CHROME_PATH")
    if configured:
        if Path(configured).is_file():
            return configured
        raise SystemExit(f"CHROME_PATH does not point to a file: {configured}")
    for candidate in BROWSER_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    for name in ("chrome", "google-chrome", "chromium", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit("No Chrome or Edge found. Install one or set CHROME_PATH.")


def print_to_pdf(browser: str, html_path: Path, pdf_path: Path) -> None:
    with tempfile.TemporaryDirectory() as profile:
        command = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-pdf-header-footer",
            f"--user-data-dir={profile}",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        raise SystemExit(f"The browser produced no PDF for {html_path.name}:\n{result.stderr[-500:]}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", default=None, help="Terms version (default: LEGAL_TERMS_VERSION)")
    args = parser.parse_args(argv)
    version = args.version or terms_version()
    browser = find_browser()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        for source, pattern, lang in DOCUMENTS:
            html_path = Path(work) / f"{source.stem}.html"
            html_path.write_text(markdown_to_html(source.read_text(encoding="utf-8"), lang=lang), encoding="utf-8")
            target = OUT_DIR / pattern.format(version=version)
            print_to_pdf(browser, html_path, target)
            print(f"{target.relative_to(ROOT)}  ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
