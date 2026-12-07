"""Cloud billing configuration (Stripe Managed Payments).

Secrets and Stripe object identifiers come from the environment. Plan
capabilities and limits stay code-owned in plans.py, so neither a browser nor
Stripe metadata can grant access: a Stripe Price only ever maps to one of the
two paid tiers named here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from types import MappingProxyType
from typing import Mapping
from zoneinfo import ZoneInfo

from plans import PlanTier


DEFAULT_STRIPE_API_VERSION = "2026-09-30.endive"

# Displayed monthly prices in euro cents, VAT included. They must match the
# Stripe Prices configured in PORTFYL_STRIPE_PRICE_*; Stripe stays the source
# of truth for what is actually charged.
MONTHLY_PRICE_CENTS = MappingProxyType({
    PlanTier.INVESTOR: 599,
    PlanTier.PRO: 999,
})

# Bump when the wording of the immediate-start consent shown before checkout
# changes, so the audit log records which text the customer accepted.
#
# 2026-11-24: the text promised a FULL refund on withdrawal within 14 days.
# 2026-12-07: pro-rata wording (variant A): on withdrawal the customer pays a
#   proportionate part for the time already used (Directive 2011/83 art. 14(3),
#   CZ civil code s. 1834) and the rest is refunded.
CHECKOUT_CONSENT_VERSION = "2026-12-07"

# First consent version whose wording told the customer about the pro-rata
# part. An order placed under an older wording was promised the full refund,
# so nothing is retained from it (art. 14(4)(a) and art. 6(5): the customer
# bears no cost they were not clearly told about). Versions are ISO dates.
PRO_RATA_CONSENT_FROM = "2026-12-07"

# Withdrawal window: within WITHDRAWAL_DAYS of the first paid ORDER of a
# subscription, deleting the workspace counts as a withdrawal (the
# subscription is cancelled and every payment refunded, minus the proportionate
# part for the time used: see ``withdrawal_retained_cents``). After it,
# deletion only cancels. One rule for the status payload, the withdrawal
# function and the deletion.
#
# The period is counted in calendar days (CZ civil code s. 1829 with s. 605 and
# s. 607): the day of the order (D) is not counted, so the window runs to the
# END of day D+14. When D+14 is a Saturday, Sunday or Czech public holiday the
# last day moves to the next working day (s. 607; the safer reading for the
# customer). The window is never shorter than 14 x 24 hours from the order.
#
# DELIBERATELY GENEROUS (Terms art. 6.1: the period ends at 24:00 of the
# consumer's LOCAL time): Portfyl does not know where the consumer is, so the
# server accepts a withdrawal until the LATEST end of that last day in any EU
# time zone (``WITHDRAWAL_ZONES``: from Martinique, UTC-4, the westernmost, to
# Reunion, UTC+4, the easternmost, with the Azores, whose clock change falls at
# midnight, named on purpose). A timely withdrawal is therefore never rejected,
# whichever EU country the consumer lives in; the cost is a few hours of extra
# time for a Czech customer, whose own deadline (``withdrawal_last_day``, the
# date the pages show) is the end of that day in Europe/Prague.
WITHDRAWAL_DAYS = 14

PRAGUE = ZoneInfo("Europe/Prague")

# The local clocks the deadline is checked against (the order does not matter).
WITHDRAWAL_ZONES = tuple(
    ZoneInfo(name)
    for name in (
        "America/Martinique",  # UTC-4, westernmost EU (outermost region)
        "America/Cayenne",     # UTC-3
        "Atlantic/Azores",     # UTC-1 / UTC+0, clock change at midnight
        "Europe/Lisbon",
        "Europe/Prague",       # the operator's and most customers' clock
        "Europe/Athens",
        "Indian/Mayotte",
        "Indian/Reunion",      # UTC+4, easternmost EU
    )
)

# Czech public holidays with a fixed date as (month, day): New Year / Day of
# the Restoration of the Independent Czech State, Labour Day, Liberation Day,
# Saints Cyril and Methodius, Jan Hus, Statehood Day, Independent
# Czechoslovak State Day, Struggle for Freedom and Democracy Day, Christmas
# Eve, Christmas Day, St Stephen's Day.
_FIXED_HOLIDAYS = (
    (1, 1), (5, 1), (5, 8), (7, 5), (7, 6), (9, 28), (10, 28), (11, 17),
    (12, 24), (12, 25), (12, 26),
)


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _easter_sunday(year: int) -> date:
    """Gregorian Easter Sunday (anonymous Gregorian / Meeus algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month, day = divmod(h + ell - 7 * m + 114, 31)
    return date(year, month, day + 1)


@lru_cache(maxsize=64)
def czech_public_holidays(year: int) -> frozenset[date]:
    """Czech public holidays of ``year``: the fixed dates plus Good Friday and
    Easter Monday."""
    easter = _easter_sunday(year)
    days = {date(year, month, day) for month, day in _FIXED_HOLIDAYS}
    days.add(easter - timedelta(days=2))
    days.add(easter + timedelta(days=1))
    return frozenset(days)


def is_czech_working_day(day: date) -> bool:
    return day.weekday() < 5 and day not in czech_public_holidays(day.year)


def _next_working_day(day: date) -> date:
    while not is_czech_working_day(day):
        day += timedelta(days=1)
    return day


def withdrawal_last_day(ordered_at: datetime | None) -> date | None:
    """The last day of the withdrawal period on the Czech calendar (the day the
    pages and e-mails name), or None without an order: D+14 (D = the Prague
    date of the order) moved forward to the next working day."""
    if ordered_at is None:
        return None
    day = as_utc(ordered_at).astimezone(PRAGUE).date() + timedelta(days=WITHDRAWAL_DAYS)
    return _next_working_day(day)


def _start_of_day_utc(day: date, zone: ZoneInfo) -> datetime:
    """The instant ``day`` begins in ``zone`` (= the previous day ends), in UTC.

    A clock change at midnight makes local 00:00 ambiguous (it happens twice) or
    nonexistent (skipped); both readings are computed and the LATER instant is
    taken, so the day is never cut short."""
    first = datetime(day.year, day.month, day.day, tzinfo=zone, fold=0)
    second = datetime(day.year, day.month, day.day, tzinfo=zone, fold=1)
    return max(first.astimezone(timezone.utc), second.astimezone(timezone.utc))


def withdrawal_ends_at(ordered_at: datetime | None) -> datetime | None:
    """End of the withdrawal window (UTC, exclusive), or None without an order.

    For every zone in ``WITHDRAWAL_ZONES``: the local date D of the order plus
    14 days, moved forward to the next Czech working day, ends at the start of
    the day after it in that zone. The latest of those instants wins (see the
    comment above ``WITHDRAWAL_DAYS``) and is never earlier than 14 x 24 h
    after the order."""
    if ordered_at is None:
        return None
    ordered = as_utc(ordered_at)
    ends = []
    for zone in WITHDRAWAL_ZONES:
        last_day = _next_working_day(ordered.astimezone(zone).date() + timedelta(days=WITHDRAWAL_DAYS))
        ends.append(_start_of_day_utc(last_day + timedelta(days=1), zone))
    return max(max(ends), ordered + timedelta(days=WITHDRAWAL_DAYS))


def withdrawal_open(ordered_at: datetime | None, now: datetime) -> bool:
    """True while ``now`` (always the SERVER clock) is before the window end."""
    ends_at = withdrawal_ends_at(ordered_at)
    return ends_at is not None and as_utc(now) < ends_at


def consent_allows_retention(consent_version: str | None) -> bool:
    """True when the stored immediate-start consent carries the pro-rata
    wording. No stored consent, or one given under the older "full refund"
    wording, means nothing may be retained."""
    if not consent_version or not isinstance(consent_version, str):
        return False
    if len(consent_version) != 10 or consent_version[4] != "-" or consent_version[7] != "-":
        return False
    return consent_version >= PRO_RATA_CONSENT_FROM


def withdrawal_retained_cents(
    paid_cents: int,
    period_start: datetime,
    period_end: datetime,
    service_started_at: datetime,
    withdrawal_sent_at: datetime,
    consent_version: str | None,
) -> int:
    """Part of ``paid_cents`` Portfyl keeps on a withdrawal: the price times the
    share of the paid period that elapsed between the start of the service and
    the moment the customer SENT the withdrawal (Directive 2011/83 art. 14(3);
    CZ civil code s. 1834).

    ``period_s`` is the real length of the paid period, ``elapsed_s`` is
    clamped to ``[0, period_s]`` (a withdrawal sent before the service started
    keeps nothing; one sent after the period keeps at most the whole price) and
    the result is floored to whole cents in the customer's favour. It is 0 when
    there is no stored consent with the pro-rata wording (art. 14(4)(a); see
    ``consent_allows_retention``) or when the amount or the period is empty,
    and never negative nor above ``paid_cents``. Example: 999 cents, 4.5 of 30
    days elapsed -> 149.
    """
    if not consent_allows_retention(consent_version):
        return 0
    paid = int(paid_cents)
    if paid <= 0:
        return 0
    period_s = int((as_utc(period_end) - as_utc(period_start)).total_seconds())
    if period_s <= 0:
        return 0
    elapsed_s = int((as_utc(withdrawal_sent_at) - as_utc(service_started_at)).total_seconds())
    elapsed_s = max(0, min(elapsed_s, period_s))
    return max(0, min(paid, paid * elapsed_s // period_s))


def billing_enabled(env: Mapping[str, str]) -> bool:
    return env.get("PORTFYL_BILLING_ENABLED", "0").strip() == "1"


@dataclass(frozen=True)
class BillingConfig:
    enabled: bool
    app_url: str
    secret_key: str | None = None
    webhook_secret: str | None = None
    api_version: str = DEFAULT_STRIPE_API_VERSION
    prices: Mapping[PlanTier, str] = field(default_factory=lambda: MappingProxyType({}))

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "BillingConfig":
        app_url = env.get("PORTFYL_APP_URL", "http://localhost:5173").strip().rstrip("/")
        if not billing_enabled(env):
            # Billing is an optional cloud boundary: the local edition and a
            # cloud deploy without payments must not depend on stale or
            # malformed Stripe variables.
            return cls(enabled=False, app_url=app_url)

        secret_key = env.get("STRIPE_SECRET_KEY", "").strip()
        webhook_secret = env.get("STRIPE_WEBHOOK_SECRET", "").strip()
        api_version = env.get("STRIPE_API_VERSION", "").strip() or DEFAULT_STRIPE_API_VERSION
        prices = {
            PlanTier.INVESTOR: env.get("PORTFYL_STRIPE_PRICE_INVESTOR", "").strip(),
            PlanTier.PRO: env.get("PORTFYL_STRIPE_PRICE_PRO", "").strip(),
        }

        missing = []
        if not secret_key:
            missing.append("STRIPE_SECRET_KEY")
        if not webhook_secret:
            missing.append("STRIPE_WEBHOOK_SECRET")
        for plan, price_id in prices.items():
            if not price_id:
                missing.append(f"PORTFYL_STRIPE_PRICE_{plan.value.upper()}")
        if missing:
            raise RuntimeError("Billing configuration is incomplete: " + ", ".join(missing))
        if not secret_key.startswith(("sk_live_", "sk_test_", "rk_live_", "rk_test_")):
            raise RuntimeError("STRIPE_SECRET_KEY must be a Stripe secret or restricted key")
        if not webhook_secret.startswith("whsec_"):
            raise RuntimeError("STRIPE_WEBHOOK_SECRET must be a Stripe webhook signing secret")
        if any(not price_id.startswith("price_") for price_id in prices.values()):
            raise RuntimeError("PORTFYL_STRIPE_PRICE_* must be Stripe Price IDs (price_...)")
        if len(set(prices.values())) != len(prices):
            raise RuntimeError("Each paid plan needs its own Stripe Price")
        if not app_url.startswith(("https://", "http://localhost")):
            raise RuntimeError("PORTFYL_APP_URL must be an https URL when billing is enabled")

        return cls(
            enabled=True,
            app_url=app_url,
            secret_key=secret_key,
            webhook_secret=webhook_secret,
            api_version=api_version,
            prices=MappingProxyType(prices),
        )

    @property
    def livemode(self) -> bool:
        return bool(self.secret_key and self.secret_key.startswith(("sk_live_", "rk_live_")))

    def price_id(self, plan: PlanTier) -> str:
        try:
            return self.prices[plan]
        except KeyError as exc:
            raise KeyError(f"No Stripe Price for plan {plan.value}") from exc

    def plan_for_price(self, price_id: str | None) -> PlanTier | None:
        for plan, configured in self.prices.items():
            if configured == price_id:
                return plan
        return None
