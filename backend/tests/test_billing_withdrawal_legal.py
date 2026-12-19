"""Withdrawal rules of the Czech civil code (s. 1829 with 605/607) and the
s. 1830a withdrawal form (Act 159/2026 Sb., from 2027-01-01).

* ``withdrawal_ends_at`` counts calendar days and accepts a withdrawal until the
  latest end of the last day in any EU time zone (deliberately generous).
* ``POST /billing/withdraw`` takes an optional name and contact e-mail, records
  the exact receipt time and confirms by e-mail in Czech local time.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from zoneinfo import ZoneInfo

import routers.billing as billing_router
from billing_config import (
    PRAGUE,
    WITHDRAWAL_DAYS,
    WITHDRAWAL_ZONES,
    _start_of_day_utc,
    czech_public_holidays,
    is_czech_working_day,
    WITHDRAWAL_BUTTON_BUFFER,
    withdrawal_ends_at,
    withdrawal_last_day,
    withdrawal_open,
)
from billing_notices import withdrawal_notice_params
from emails.catalog import format_date_prague, format_datetime_prague
from models import AuditLog, Subscription
from tests.test_billing import (  # noqa: F401 - fixtures are imported by name
    ENV,
    _subscribed,
)
from tests.test_billing_w6 import (  # noqa: F401
    RefundingStripe,
    _mailer,
    _subscribed_refundable,
    config,
)


def utc(*args) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Czech public holidays
# ---------------------------------------------------------------------------


def test_fixed_czech_holidays_are_listed():
    holidays = czech_public_holidays(2026)
    for month, day in [(1, 1), (5, 1), (5, 8), (7, 5), (7, 6), (9, 28), (10, 28), (11, 17), (12, 24), (12, 25), (12, 26)]:
        assert date(2026, month, day) in holidays


@pytest.mark.parametrize(
    "year, good_friday, easter_monday",
    [
        (2025, date(2025, 4, 18), date(2025, 4, 21)),
        (2026, date(2026, 4, 3), date(2026, 4, 6)),
        (2027, date(2027, 3, 26), date(2027, 3, 29)),
        (2038, date(2038, 4, 23), date(2038, 4, 26)),
    ],
)
def test_good_friday_and_easter_monday_are_holidays(year, good_friday, easter_monday):
    holidays = czech_public_holidays(year)
    assert good_friday in holidays and easter_monday in holidays


def test_working_day_skips_weekends_and_holidays():
    assert is_czech_working_day(date(2026, 3, 18))  # Wednesday
    assert not is_czech_working_day(date(2026, 3, 21))  # Saturday
    assert not is_czech_working_day(date(2026, 3, 22))  # Sunday
    assert not is_czech_working_day(date(2026, 12, 24))  # Christmas Eve, Thursday
    assert not is_czech_working_day(date(2026, 4, 3))  # Good Friday


# ---------------------------------------------------------------------------
# The deadline
#
# The server accepts a withdrawal until the LATEST end of the last day in any EU
# time zone (billing_config.WITHDRAWAL_ZONES), so a timely withdrawal is never
# refused whichever clock the consumer lives by. The Czech customer's own
# deadline (the date the pages show) is `withdrawal_last_day`.
# ---------------------------------------------------------------------------

AZORES = ZoneInfo("Atlantic/Azores")
MARTINIQUE = ZoneInfo("America/Martinique")


def end_of_last_day_in(ordered: datetime, zone: ZoneInfo) -> datetime:
    """Reference rule, written independently of the implementation: the end
    (UTC) of day D+14 in ``zone``, D being the local date of the order, moved
    to the next Czech working day; the later reading of an ambiguous or skipped
    local midnight."""
    last_day = ordered.astimezone(zone).date() + timedelta(days=14)
    while not is_czech_working_day(last_day):
        last_day += timedelta(days=1)
    midnight = last_day + timedelta(days=1)
    readings = [
        datetime(midnight.year, midnight.month, midnight.day, tzinfo=zone, fold=fold).astimezone(timezone.utc)
        for fold in (0, 1)
    ]
    return max(readings)


def test_last_day_is_the_czech_calendar_day_d_plus_14():
    # Wednesday 2026-03-04 12:00 UTC (13:00 CET): D+14 = Wed 2026-03-18.
    assert withdrawal_last_day(utc(2026, 3, 4, 12)) == date(2026, 3, 18)
    assert withdrawal_last_day(None) is None
    # 23:30 UTC on March 4 is 00:30 CET on March 5: D = March 5 -> March 19.
    assert withdrawal_last_day(utc(2026, 3, 4, 23, 30)) == date(2026, 3, 19)


def test_window_ends_when_the_last_day_ends_in_the_westernmost_eu_zone():
    # D+14 = Wed 2026-03-18 is a working day. Prague's day ends 23:00 UTC; the
    # day ends later in Martinique (UTC-4, the westernmost EU zone): 04:00 UTC.
    ends_at = withdrawal_ends_at(utc(2026, 3, 4, 12))
    assert ends_at == utc(2026, 3, 19, 4)
    assert ends_at > end_of_last_day_in(utc(2026, 3, 4, 12), PRAGUE)
    assert ends_at >= end_of_last_day_in(utc(2026, 3, 4, 12), AZORES)


def test_window_without_an_order_has_no_end():
    assert withdrawal_ends_at(None) is None
    assert withdrawal_open(None, utc(2026, 3, 4)) is False


def test_a_czech_customer_at_23_59_prague_on_the_last_day_is_still_in_time():
    ordered = utc(2026, 3, 4, 12)
    assert withdrawal_open(ordered, utc(2026, 3, 18, 22, 59)) is True  # 23:59 CET on March 18
    assert withdrawal_open(ordered, utc(2026, 3, 19, 0, 30)) is True  # a few hours later: generous
    # Still open at the legal end (04:00 UTC) and for the 3-day button buffer.
    assert withdrawal_open(ordered, utc(2026, 3, 19, 4)) is True
    assert withdrawal_open(ordered, utc(2026, 3, 22, 4)) is False


@pytest.mark.parametrize(
    "ordered, last_day_end_azores",
    [
        # Winter (UTC-1): the Azores day ends at 01:00 UTC.
        (utc(2026, 1, 7, 12), utc(2026, 1, 22, 1)),
        # Summer (UTC+0): it ends at 00:00 UTC.
        (utc(2026, 7, 1, 12), utc(2026, 7, 16, 0)),
    ],
)
def test_an_azores_customer_is_in_time_until_midnight_azores_time(ordered, last_day_end_azores):
    assert end_of_last_day_in(ordered, AZORES) == last_day_end_azores
    just_before = last_day_end_azores - timedelta(minutes=1)  # 23:59 in the Azores
    assert withdrawal_open(ordered, just_before) is True
    assert withdrawal_ends_at(ordered) >= last_day_end_azores


def test_the_azores_clock_changes_at_midnight_and_the_day_is_never_cut_short():
    # Spring: the clocks jump from 00:00 (UTC-1) to 01:00 (UTC+0), so local
    # midnight of March 29 does not exist; the day before ends at 01:00 UTC.
    assert _start_of_day_utc(date(2026, 3, 29), AZORES) == utc(2026, 3, 29, 1)
    assert _start_of_day_utc(date(2026, 3, 30), AZORES) == utc(2026, 3, 30, 0)
    # Autumn: 00:00-01:00 happens twice on October 25; the later reading counts,
    # so the day before ends at 01:00 UTC rather than 00:00 UTC.
    assert _start_of_day_utc(date(2026, 10, 25), AZORES) == utc(2026, 10, 25, 1)
    assert _start_of_day_utc(date(2026, 1, 15), AZORES) == utc(2026, 1, 15, 1)
    assert _start_of_day_utc(date(2026, 7, 15), AZORES) == utc(2026, 7, 15, 0)


def test_window_across_the_spring_dst_change_in_prague():
    # Ordered in CET (UTC+1), ends in CEST (UTC+2): Prague midnight is 22:00
    # UTC. D = Tue 2026-03-17, D+14 = Tue 2026-03-31.
    ordered = utc(2026, 3, 17, 12)
    assert end_of_last_day_in(ordered, PRAGUE) == utc(2026, 3, 31, 22)
    assert withdrawal_ends_at(ordered) == utc(2026, 4, 1, 4)  # Martinique's midnight


def test_window_across_the_autumn_dst_change_in_prague():
    ordered = utc(2026, 10, 12, 12)  # D = Mon 2026-10-12, D+14 = Mon 2026-10-26
    assert end_of_last_day_in(ordered, PRAGUE) == utc(2026, 10, 26, 23)
    assert withdrawal_ends_at(ordered) == utc(2026, 10, 27, 4)
    assert withdrawal_ends_at(ordered) - ordered >= timedelta(days=14)


def test_dst_change_day_as_the_last_day_moves_to_the_next_working_day():
    # D+14 = Sunday 2026-03-29 (the clocks go forward that night) -> Monday
    # 2026-03-30, which ends 00:00 CEST on March 31 = 22:00 UTC on March 30 in
    # Prague and 04:00 UTC on March 31 in Martinique.
    ordered = utc(2026, 3, 15, 12)
    assert withdrawal_last_day(ordered) == date(2026, 3, 30)
    assert end_of_last_day_in(ordered, PRAGUE) == utc(2026, 3, 30, 22)
    assert withdrawal_ends_at(ordered) == utc(2026, 3, 31, 4)


def test_window_is_never_shorter_than_14_times_24_hours_across_the_spring_change():
    # 23:30 CET on Tue 2026-03-17: the Prague calendar-day end (22:00 UTC on
    # March 31) would be 30 minutes short of 14 x 24 h; later zones cover it.
    ordered = utc(2026, 3, 17, 22, 30)
    assert withdrawal_ends_at(ordered) >= ordered + timedelta(days=14) == utc(2026, 3, 31, 22, 30)


@pytest.mark.parametrize("ordered", [utc(2026, 3, 7, 12), utc(2026, 3, 8, 12)])
def test_a_weekend_last_day_moves_to_the_next_working_day(ordered):
    # Ordered on a Saturday / Sunday: D+14 is again a Saturday / Sunday, so the
    # last day is Monday 2026-03-23.
    assert withdrawal_last_day(ordered) == date(2026, 3, 23)
    assert end_of_last_day_in(ordered, PRAGUE) == utc(2026, 3, 23, 23)
    assert withdrawal_ends_at(ordered) == utc(2026, 3, 24, 4)


def test_a_holiday_last_day_moves_past_the_holiday_run():
    # D = Thu 2026-12-10, D+14 = Thu 2026-12-24 (Christmas Eve), then the 25th
    # and 26th (holidays), the 27th (Sunday): the last day is Monday the 28th.
    ordered = utc(2026, 12, 10, 12)
    assert withdrawal_last_day(ordered) == date(2026, 12, 28)
    assert end_of_last_day_in(ordered, PRAGUE) == utc(2026, 12, 28, 23)
    assert withdrawal_ends_at(ordered) == utc(2026, 12, 29, 4)


def test_good_friday_last_day_runs_through_easter_monday():
    # D = Fri 2026-03-20, D+14 = Good Friday 2026-04-03; the weekend and Easter
    # Monday (April 6) follow, so the last day is Tuesday April 7.
    ordered = utc(2026, 3, 20, 12)
    assert withdrawal_last_day(ordered) == date(2026, 4, 7)
    assert end_of_last_day_in(ordered, PRAGUE) == utc(2026, 4, 7, 22)
    assert withdrawal_ends_at(ordered) == utc(2026, 4, 8, 4)


def test_window_never_rejects_a_timely_withdrawal_in_any_eu_zone():
    ordered = utc(2026, 1, 1, 0, 7)
    checked = 0
    while ordered < utc(2027, 12, 31):
        ends_at = withdrawal_ends_at(ordered)
        assert ends_at >= ordered + timedelta(days=WITHDRAWAL_DAYS), ordered
        # Never absurdly long either: a holiday run (at most 5 days) plus the
        # spread between the EU zones (about 1 day).
        assert ends_at < ordered + timedelta(days=WITHDRAWAL_DAYS + 7), ordered
        for zone in WITHDRAWAL_ZONES:
            assert ends_at >= end_of_last_day_in(ordered, zone), (ordered, zone)
        # Whoever the customer is, at least the Czech day and the Azores day.
        assert ends_at >= end_of_last_day_in(ordered, PRAGUE), ordered
        assert ends_at >= end_of_last_day_in(ordered, AZORES), ordered
        assert ends_at >= end_of_last_day_in(ordered, MARTINIQUE), ordered
        ordered += timedelta(minutes=97)
        checked += 1
    assert checked > 10000


def test_withdrawal_open_boundary_is_the_end_of_the_window_plus_the_button_buffer():
    ordered = utc(2026, 3, 4, 12)
    ends_at = withdrawal_ends_at(ordered)
    assert withdrawal_open(ordered, ends_at - timedelta(seconds=1)) is True
    assert withdrawal_open(ordered, ends_at) is True  # inside the 3-day buffer
    assert withdrawal_open(ordered, ends_at + WITHDRAWAL_BUTTON_BUFFER - timedelta(seconds=1)) is True
    assert withdrawal_open(ordered, ends_at + WITHDRAWAL_BUTTON_BUFFER) is False
    # An order is still withdrawable late on D+14 (calendar day), which the
    # old "exactly 14 x 24 h" rule would have refused.
    assert withdrawal_open(ordered, utc(2026, 3, 18, 22, 59)) is True


# ---------------------------------------------------------------------------
# Czech-local formatting of the confirmation
# ---------------------------------------------------------------------------


def test_receipt_time_is_formatted_in_prague_time_with_the_zone():
    assert format_datetime_prague(utc(2026, 1, 15, 23, 30), "en") == "16 January 2026, 00:30 CET"
    assert format_datetime_prague(utc(2026, 7, 1, 22, 30), "en") == "2 July 2026, 00:30 CEST"
    assert format_datetime_prague(utc(2026, 1, 15, 23, 30), "cs") == "16. ledna 2026, 00:30 CET"
    assert format_date_prague(utc(2026, 1, 15, 23, 30), "en") == "16 January 2026"


def test_notice_params_carry_contract_dates_and_refund():
    params = withdrawal_notice_params(
        email="a@example.com", plan="investor", received_at=utc(2026, 7, 1, 22, 30), lang="en",
        amount_cents=599, currency="eur", ordered_at=utc(2026, 6, 20, 9, 0),
    )
    assert params["plan"] == "Investor"
    assert params["order_date"] == "20 June 2026"
    assert params["datetime"] == "2 July 2026, 00:30 CEST"
    assert params["amount"] == "5.99 EUR"


# ---------------------------------------------------------------------------
# The withdrawal form
# ---------------------------------------------------------------------------


def test_form_fields_are_optional_and_cleaned():
    assert billing_router.WithdrawPayload().full_name is None
    assert billing_router.WithdrawPayload().contact_email is None
    cleaned = billing_router.WithdrawPayload(full_name="  Jana Nováková  ", contact_email=" jana@example.com ")
    assert cleaned.full_name == "Jana Nováková" and cleaned.contact_email == "jana@example.com"
    blank = billing_router.WithdrawPayload(full_name="   ", contact_email="  ")
    assert blank.full_name is None and blank.contact_email is None


@pytest.mark.parametrize(
    "bad", ["not-an-email", "a@b", "a b@example.com", "a@example.com\nBcc: x@example.com", "@example.com", "a@@example.com"],
)
def test_form_rejects_an_invalid_contact_email(bad):
    with pytest.raises(ValidationError):
        billing_router.WithdrawPayload(contact_email=bad)


def test_form_enforces_the_length_limits():
    billing_router.WithdrawPayload(full_name="x" * 200)
    with pytest.raises(ValidationError):
        billing_router.WithdrawPayload(full_name="x" * 201)
    long_local = "a" * 64
    with pytest.raises(ValidationError):
        billing_router.WithdrawPayload(contact_email=f"{long_local}@{'d' * 63}.{'d' * 63}.{'d' * 63}.{'d' * 63}.com")


def _withdraw(db, request_context, config, stripe, payload, mailer):
    from tests.test_billing import _fake_request

    return billing_router.withdraw_from_contract(
        payload, _fake_request(config),
        db=db, context=request_context, client=stripe, config=config, mailer=mailer,
    )


def test_withdrawal_records_the_receipt_and_confirms_to_both_addresses(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    ordered_at = db_session.scalar(select(Subscription)).created_at
    mailer = _mailer()

    before = datetime.now(timezone.utc)
    result = _withdraw(
        db_session, request_context, config, stripe,
        billing_router.WithdrawPayload(lang="en", full_name=" Jana Nováková ", contact_email="jana.kontakt@example.org"),
        mailer,
    )
    after = datetime.now(timezone.utc)

    received_at = datetime.fromisoformat(result["withdrawal"]["received_at"])
    assert received_at.utcoffset() == timedelta(0) and before <= received_at <= after
    assert result["withdrawal"]["refunded"] is True

    requested = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.withdrawal.requested")).one()
    assert requested.event_metadata["received_at"] == result["withdrawal"]["received_at"]
    assert requested.event_metadata["full_name"] == "Jana Nováková"
    assert requested.event_metadata["contact_email_given"] is True
    everything = json.dumps([row.event_metadata for row in db_session.scalars(select(AuditLog)).all()])
    assert "jana.kontakt@example.org" not in everything  # the raw address is never logged

    assert [m.to for m in mailer.transport.sent] == [request_context.user.email, "jana.kontakt@example.org"]
    for message in mailer.transport.sent:
        assert message.tag == "withdrawal_confirmed"
        assert "Investor" in message.text
        assert format_date_prague(ordered_at, "en") in message.text  # the order date
        assert format_datetime_prague(received_at, "en") in message.text  # receipt date and time, Prague
        assert ("CET" in message.text) or ("CEST" in message.text)
        assert "5.99 EUR" in message.text  # the refund outcome


def test_withdrawal_without_the_form_still_works_and_sends_one_e_mail(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    mailer = _mailer()

    result = _withdraw(db_session, request_context, config, stripe, billing_router.WithdrawPayload(lang="cs"), mailer)

    assert "received_at" in result["withdrawal"]
    requested = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.withdrawal.requested")).one()
    assert requested.event_metadata["full_name"] is None
    assert requested.event_metadata["contact_email_given"] is False
    assert [m.to for m in mailer.transport.sent] == [request_context.user.email]


def test_withdrawal_with_the_account_address_as_contact_sends_only_one_e_mail(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    mailer = _mailer()

    _withdraw(
        db_session, request_context, config, stripe,
        billing_router.WithdrawPayload(lang="en", contact_email=request_context.user.email.upper()),
        mailer,
    )

    assert [m.to for m in mailer.transport.sent] == [request_context.user.email]
