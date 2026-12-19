"""Short, dependency-free labels for a session's User-Agent and country.

Shared by the sessions API (routers/auth.py) and sign-in alerts
(sign_in_alerts.py). Deliberately coarse: browser family + OS family only.
"""

from __future__ import annotations

import re
from typing import Mapping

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
# Where each browser family keeps its major version. Safari's is the
# `Version/` token; every other family has its own marker.
_VERSIONS = {
    "Edge": re.compile(r"Edg(?:e|A|iOS)?/(\d{1,4})"),
    "Opera": re.compile(r"OPR/(\d{1,4})"),
    "Samsung Internet": re.compile(r"SamsungBrowser/(\d{1,4})"),
    "Firefox": re.compile(r"(?:Firefox|FxiOS)/(\d{1,4})"),
    "Chrome": re.compile(r"(?:Chrome|CriOS)/(\d{1,4})"),
    "Safari": re.compile(r"Version/(\d{1,4})"),
}
AUDIT_USER_AGENT_MAX = 64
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


def audit_user_agent(user_agent: str | None) -> str:
    """Coarse form stored in the audit log instead of the raw header.

    "Chrome 131 / Windows": browser family, major version and OS family only,
    at most `AUDIT_USER_AGENT_MAX` characters. Nothing that could single out a
    device (build numbers, device models, extensions) survives. An unknown
    browser and OS give "" so no free-form header text is ever kept.
    """
    ua = (user_agent or "")[:512]
    browser, os_name = device_family(ua)
    if browser == UNKNOWN and os_name == UNKNOWN:
        return ""
    parts = []
    if browser != UNKNOWN:
        version = _VERSIONS[browser].search(ua)
        parts.append(f"{browser} {version.group(1)}" if version else browser)
    if os_name != UNKNOWN:
        parts.append(os_name)
    return " / ".join(parts)[:AUDIT_USER_AGENT_MAX]


def normalize_country(value: str | None) -> str | None:
    """Two-letter uppercase country code (Cloudflare style), else None."""
    code = (value or "").strip().upper()
    if not _COUNTRY.match(code) or code in _NOT_A_COUNTRY:
        return None
    return code


# Set by the Cloudflare Worker `portfyl-beta-proxy` (deploy/cloudflare/proxy.js)
# from `request.cf.country`; CF-IPCountry did not reach Cloud Run through it.
COUNTRY_HEADER = "X-Portfyl-Country"


def request_country(headers: Mapping[str, str]) -> str | None:
    """Country code of a request: the Worker's header, else CF-IPCountry.

    Only call this for a request that already passed the trusted-edge check
    (cloud_gate.py verifies X-Portfyl-Edge-Token for every /api request in the
    cloud edition), because both headers are otherwise client-controlled. An
    invalid Worker value falls back to CF-IPCountry. Never reads the IP.
    """
    return normalize_country(headers.get(COUNTRY_HEADER)) or normalize_country(
        headers.get("CF-IPCountry")
    )
