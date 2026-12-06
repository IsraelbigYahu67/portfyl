"""Withdrawal rules of the Czech civil code (s. 1829 with 605/607) and the
s. 1830a withdrawal form (Act 159/2026 Sb., from 2027-01-01).

* ``withdrawal_ends_at`` counts calendar days in Europe/Prague time.
* ``POST /billing/withdraw`` takes an optional name and contact e-mail, records
  the exact receipt time and confirms by e-mail in Czech local time.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy import select

import routers.billing as billing_router
from billing_config import (
    PRAGUE,
    WITHDRAWAL_DAYS,
    czech_public_holidays,
    is_czech_working_day,
    withdrawal_ends_at,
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
# ---------------------------------------------------------------------------


def test_window_ends_at_midnight_prague_after_day_d_plus_14():
    # Wednesday 2026-03-04 12:00 UTC (13:00 CET): D+14 = Wed 2026-03-18, which
    # is a working day, so the window ends 00:00 CET on 2026-03-19.
    assert withdrawal_ends_at(utc(2026, 3, 4, 12)) == utc(2026, 3, 18, 23)


def test_order_at_2330_prague_time_counts_that_local_day():
    # 23:30 CET on Wednesday 2026-03-04 is 22:30 UTC, still D = March 4.
    ordered = utc(2026, 3, 4, 22, 30)
    assert ordered.astimezone(PRAGUE).hour == 23
    assert withdrawal_ends_at(ordered) == utc(2026, 3, 18, 23)


def test_order_just_after_prague_midnight_counts_the_next_local_day():
    # 23:30 UTC on March 4 is 00:30 CET on March 5: D = March 5 (Thursday), so
    # D+14 = Thursday 2026-03-19 and the window ends 00:00 CET on March 20.
    ordered = utc(2026, 3, 4, 23, 30)
    assert ordered.astimezone(PRAGUE).day == 5
    assert withdrawal_ends_at(ordered) == utc(2026, 3, 19, 23)


def test_window_across_the_spring_dst_change_ends_at_prague_midnight():
    # Ordered in CET (UTC+1), ends in CEST (UTC+2): 00:00 CEST = 22:00 UTC.
    # D = Tue 2026-03-17, D+14 = Tue 2026-03-31, end 00:00 CEST on April 1.
    assert withdrawal_ends_at(utc(2026, 3, 17, 12)) == utc(2026, 3, 31, 22)


def test_window_across_the_autumn_dst_change_ends_at_prague_midnight():
    # Ordered in CEST (UTC+2), ends in CET (UTC+1): 00:00 CET = 23:00 UTC.
    # D = Mon 2026-10-12, D+14 = Mon 2026-10-26, end 00:00 CET on October 27.
    ordered = utc(2026, 10, 12, 12)
    assert withdrawal_ends_at(ordered) == utc(2026, 10, 26, 23)
    assert withdrawal_ends_at(ordered) - ordered >= timedelta(days=14)


def test_dst_change_day_as_the_last_day_moves_to_the_next_working_day():
    # D+14 = Sunday 2026-03-29 (the clocks go forward that night) -> Monday
    # 2026-03-30 -> ends 00:00 CEST on March 31 = 22:00 UTC on March 30.
    assert withdrawal_ends_at(utc(2026, 3, 15, 12)) == utc(2026, 3, 30, 22)


def test_window_is_never_shorter_than_14_times_24_hours_across_the_spring_change():
    # 23:30 CET on Tue 2026-03-17: the calendar-day end (00:00 CEST on April 1
    # = 22:00 UTC) would be 30 minutes short of 14 x 24 h because the clocks
    # go forward inside the window, so the 14 x 24 h floor applies.
    ordered = utc(2026, 3, 17, 22, 30)
    assert withdrawal_ends_at(ordered) == ordered + timedelta(days=14) == utc(2026, 3, 31, 22, 30)


@pytest.mark.parametrize("ordered", [utc(2026, 3, 7, 12), utc(2026, 3, 8, 12)])
def test_a_weekend_last_day_moves_to_the_next_working_day(ordered):
    # Ordered on a Saturday / Sunday: D+14 is again a Saturday / Sunday, so
    # the last day is Monday 2026-03-23 and the window ends 00:00 CET on 24th.
    assert withdrawal_ends_at(ordered) == utc(2026, 3, 23, 23)


def test_a_holiday_last_day_moves_past_the_holiday_run():
    # D = Thu 2026-12-10, D+14 = Thu 2026-12-24 (Christmas Eve), then the 25th
    # and 26th (holidays), the 27th (Sunday): the last day is Monday the 28th.
    assert withdrawal_ends_at(utc(2026, 12, 10, 12)) == utc(2026, 12, 28, 23)


def test_good_friday_last_day_runs_through_easter_monday():
    # D = Fri 2026-03-20, D+14 = Good Friday 2026-04-03; the weekend and Easter
    # Monday (April 6) follow, so the last day is Tuesday April 7 and the
    # window ends 00:00 CEST on April 8 = 22:00 UTC on April 7.
    assert withdrawal_ends_at(utc(2026, 3, 20, 12)) == utc(2026, 4, 7, 22)


def test_window_is_never_shorter_than_14_times_24_hours():
    start = utc(2026, 1, 1, 0, 7)
    ordered = start
    checked = 0
    while ordered < utc(2027, 12, 31):
        ends_at = withdrawal_ends_at(ordered)
        assert ends_at >= ordered + timedelta(days=WITHDRAWAL_DAYS), ordered
        # Never absurdly long either: at most a weekend plus a holiday run.
        assert ends_at < ordered + timedelta(days=WITHDRAWAL_DAYS + 7), ordered
        local_end = ends_at.astimezone(PRAGUE)
        # Always local midnight, except where the 14 x 24 h floor applies.
        assert (local_end.hour, local_end.minute) == (0, 0) or ends_at == ordered + timedelta(days=14), ordered
        ordered += timedelta(minutes=97)
        checked += 1
    assert checked > 10000


def test_withdrawal_open_boundary_is_the_end_of_the_last_day():
    ordered = utc(2026, 3, 4, 12)
    ends_at = withdrawal_ends_at(ordered)
    assert withdrawal_open(ordered, ends_at - timedelta(seconds=1)) is True
    assert withdrawal_open(ordered, ends_at) is False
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
