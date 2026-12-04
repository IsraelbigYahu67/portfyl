"""One parser for every untrusted XML string (broker responses and uploads).

XML entity tricks (XXE, "billion laughs" expansion) all need a DTD, and no
broker document Portfyl reads has one. The stdlib expat parser already blocks
external entities and newer expat versions limit entity expansion; refusing
any DOCTYPE or ENTITY declaration outright is defence in depth that closes
the whole class regardless of the expat version in the image.

The check is a case-insensitive substring scan of the whole text, so a
declaration hidden behind a BOM, leading whitespace or lowercase letters is
still refused. A false positive (the text inside a CDATA section or comment)
is accepted: no real broker file contains those strings.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET


class UnsafeXmlError(ET.ParseError):
    """The XML declares a DOCTYPE or entity. Subclasses ParseError so existing
    `except ET.ParseError` handlers keep working."""


def parse_untrusted_xml(text: str) -> ET.Element:
    upper = text.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise UnsafeXmlError("XML must not contain a DOCTYPE or entity declarations")
    return ET.fromstring(text)
