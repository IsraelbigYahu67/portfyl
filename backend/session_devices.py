"""Short, dependency-free labels for a session's User-Agent and country.

Shared by the sessions API (routers/auth.py) and sign-in alerts
(sign_in_alerts.py). Deliberately coarse: browser family + OS family only.
"""

from __future__ import annotations

import re

# Order matters: Edge/Opera/Samsung UAs also contain "Chrome", and Chrome's
# contains "Safari". iOS UAs contain "Mac OS X", Android's contain "Linux".
_BROWSERS = (
    ("Edge", re.compile(r"Edg(?:e|A|iOS)?/")),
    ("Opera", re.compile(r"OPR/|Opera")),
    ("Samsung Internet", re.compile(r"SamsungBrowser/")),
    ("Firefox", re.compile(r"Firefox/|FxiOS/")),
    ("Chrome", re.compile(r"Chrome/|CriOS/")),
    ("Safari", re.compile(r"Safari/")),
)
_OSES = (
    ("iOS", re.compile(r"iPhone|iPad|iPod")),
    ("Android", re.compile(r"Android")),
    ("Windows", re.compile(r"Windows")),
    ("ChromeOS", re.compile(r"CrOS")),
    ("macOS", re.compile(r"Mac OS X|Macintosh")),
    ("Linux", re.compile(r"Linux")),
)
UNKNOWN = "Unknown"
_COUNTRY = re.compile(r"^[A-Z]{2}$")
# Cloudflare: XX = unknown, T1 = Tor.
_NOT_A_COUNTRY = frozenset({"XX", "T1"})


def _first(table: tuple[tuple[str, re.Pattern[str]], ...], user_agent: str) -> str:
    for name, pattern in table:
        if pattern.search(user_agent):
            return name
    return UNKNOWN


def device_family(user_agent: str | None) -> tuple[str, str]:
    """(browser family, OS family); either may be UNKNOWN."""
    ua = (user_agent or "")[:512]
    if not ua:
        return (UNKNOWN, UNKNOWN)
    return (_first(_BROWSERS, ua), _first(_OSES, ua))


def device_label(user_agent: str | None) -> str:
    """English label such as "Chrome on Windows" (used in e-mails/logs)."""
    browser, os_name = device_family(user_agent)
    if browser == UNKNOWN and os_name == UNKNOWN:
        return "Unknown device"
    if os_name == UNKNOWN:
        return browser
    if browser == UNKNOWN:
        return os_name
    return f"{browser} on {os_name}"


def normalize_country(value: str | None) -> str | None:
    """Two-letter uppercase country code from CF-IPCountry, else None."""
    code = (value or "").strip().upper()
    if not _COUNTRY.match(code) or code in _NOT_A_COUNTRY:
        return None
    return code
