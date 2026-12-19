"""Who operates Portfyl: the seller's identity for e-mails and price lists.

The name, address, company ID and e-mail are the ones in article 1 of the
Terms of Service. The telephone number is the one value that is not in code:
the owner sets it in ``PORTFYL_OPERATOR_PHONE`` (a voicemail number is enough),
and anything that shows it must leave it out when it is not set.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

PHONE_ENV = "PORTFYL_OPERATOR_PHONE"


@dataclass(frozen=True)
class OperatorIdentity:
    name: str
    address: str
    company_id: str  # IČO
    email: str


OPERATOR = OperatorIdentity(
    name="Jakub Zoubek",
    address="Brusinková 1983, 252 28 Černošice",
    company_id="67772366",
    email="support@portfyl.com",
)


def operator_phone(env: Mapping[str, str]) -> str | None:
    """The operator's telephone number, or ``None`` when it is not set."""
    value = env.get(PHONE_ENV)
    if value is None:
        return None
    return str(value).strip() or None
