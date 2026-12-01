"""Browser/OS family labels and the country code helper."""
from __future__ import annotations

import pytest

from session_devices import device_family, device_label, normalize_country

CHROME_WIN = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
EDGE_WIN = CHROME_WIN + " Edg/126.0.0.0"
SAFARI_MAC = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Safari/605.1.15"
)
SAFARI_IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)
CHROME_ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
)
FIREFOX_LINUX = "Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0"
SAMSUNG = (
    "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36"
)
OPERA = CHROME_WIN + " OPR/111.0.0.0"
CRIOS = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) CriOS/126.0.6478.153 Mobile/15E148 Safari/604.1"
)


@pytest.mark.parametrize(
    ("user_agent", "family", "label"),
    [
        (CHROME_WIN, ("Chrome", "Windows"), "Chrome on Windows"),
        (EDGE_WIN, ("Edge", "Windows"), "Edge on Windows"),
        (SAFARI_MAC, ("Safari", "macOS"), "Safari on macOS"),
        (SAFARI_IPHONE, ("Safari", "iOS"), "Safari on iOS"),
        (CHROME_ANDROID, ("Chrome", "Android"), "Chrome on Android"),
        (FIREFOX_LINUX, ("Firefox", "Linux"), "Firefox on Linux"),
        (SAMSUNG, ("Samsung Internet", "Android"), "Samsung Internet on Android"),
        (OPERA, ("Opera", "Windows"), "Opera on Windows"),
        (CRIOS, ("Chrome", "iOS"), "Chrome on iOS"),
        ("", ("Unknown", "Unknown"), "Unknown device"),
        (None, ("Unknown", "Unknown"), "Unknown device"),
        ("garbage \x00 text", ("Unknown", "Unknown"), "Unknown device"),
        ("curl/8.0", ("Unknown", "Unknown"), "Unknown device"),
        ("Foo (Windows NT 10.0)", ("Unknown", "Windows"), "Windows"),
        ("Firefox/127.0", ("Firefox", "Unknown"), "Firefox"),
    ],
)
def test_device_family_and_label(user_agent, family, label):
    assert device_family(user_agent) == family
    assert device_label(user_agent) == label


def test_a_huge_user_agent_is_truncated_not_scanned():
    assert device_family("x" * 100_000 + CHROME_WIN) == ("Unknown", "Unknown")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("CZ", "CZ"),
        ("cz", "CZ"),
        (" de ", "DE"),
        ("XX", None),
        ("T1", None),
        ("", None),
        (None, None),
        ("CZE", None),
        ("1A", None),
        ("C", None),
    ],
)
def test_normalize_country(value, expected):
    assert normalize_country(value) == expected
