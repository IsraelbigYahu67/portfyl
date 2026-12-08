"""Shared bits of the plain-array list endpoints (roadmap W4 item 58).

A list endpoint that returns a bare JSON array keeps that shape (clients and the
tenancy matrix depend on it) and stops at a hard maximum. So that a client can
tell "this is everything" from "this is the first page", the response also
carries the size of the whole list in the ``X-Total-Count`` header, and the
endpoint takes ``limit`` / ``offset`` to read on. Cross-origin clients (the
mobile app) need the header exposed: ``main.py`` lists it in the CORS
``expose_headers``.
"""
from __future__ import annotations

from fastapi import Response

TOTAL_COUNT_HEADER = "X-Total-Count"


def expose_total(response: Response | None, total: int) -> None:
    """Tell the client how many rows the whole list has (not just this page).
    `response` is None when an endpoint function is called directly (tests)."""
    if response is not None:
        response.headers[TOTAL_COUNT_HEADER] = str(total)
