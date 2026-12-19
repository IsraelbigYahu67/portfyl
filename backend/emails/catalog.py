"""E-mail copy model: kinds, content shape, languages, English source copy.

An e-mail definition is only text; layout lives in ``render.py``. English is
the source and the fallback. Other languages are modules
``emails.locales.<code>`` exposing a ``LOCALE`` attribute (added separately).

Placeholders are ``{name}``; the only markup is ``**bold**``. Both are handled
(and every value escaped) by ``render.py``.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import Enum
from typing import Literal, Mapping
from zoneinfo import ZoneInfo

LANGUAGES: tuple[str, ...] = ("cs", "en", "de", "fr", "es", "it", "pt", "pl", "nl")
SOURCE_LANGUAGE = "en"

# Placeholder names a template may use. (Callers may still pass a leftover
# ``retained`` param: render ignores params no template uses; nothing is retained now.)
PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "email", "date", "plan", "price", "broker", "datetime", "device", "country", "amount",
        "order_date", "terms_version", "consent_datetime", "consent_version", "reason",
        "phone", "withdrawal_url",
    }
)


class EmailKind(str, Enum):
    VERIFY_EMAIL = "verify_email"
    PASSWORD_RESET = "password_reset"
    PASSWORD_CHANGED = "password_changed"
    ACCOUNT_DELETION_SCHEDULED = "account_deletion_scheduled"
    ACCOUNT_DELETED = "account_deleted"
    NEW_SIGN_IN = "new_sign_in"
    WITHDRAWAL_CONFIRMED = "withdrawal_confirmed"
    PAYMENT_FAILED = "payment_failed"
    SUBSCRIPTION_CONFIRMED = "subscription_confirmed"
    SUBSCRIPTION_DOWNGRADED = "subscription_downgraded"  # unpaid, fell back to Free
    ACCOUNT_RESTRICTED = "account_restricted"
    # Optional lifecycle e-mails (roadmap 192); sent only to users who opted in.
    WELCOME_TIPS = "welcome_tips"
    IMPORT_NUDGE = "import_nudge"
    TRIAL_ENDING = "trial_ending"


@dataclass(frozen=True)
class EmailSection:
    """A titled block under the facts, for the few long, legally required
    e-mails (the contract confirmation). ``lines`` are a bulleted list, or, when
    ``boxed``, plain lines in a grey well (the model withdrawal form)."""

    heading: str
    paragraphs: tuple[str, ...] = ()
    lines: tuple[str, ...] = ()
    boxed: bool = False


@dataclass(frozen=True)
class EmailContent:
    """One e-mail in one language."""

    subject: str
    preheader: str  # inbox preview line, hidden in the body
    heading: str
    paragraphs: tuple[str, ...]  # 1-2
    bullets: tuple[str, ...] = ()
    facts: tuple[tuple[str, str], ...] = ()  # (label, value)
    sections: tuple[EmailSection, ...] = ()  # after the facts, before the button
    button: str | None = None  # label; the URL comes from the caller
    note: str = ""  # grey line under the button
    link: str | None = None  # label of a text link under the note; URL from the caller
    footer_reason: Literal["account", "address", "lifecycle"] = "account"


@dataclass(frozen=True)
class Locale:
    """All copy of one language."""

    messages: Mapping[EmailKind, EmailContent]
    footer_reasons: Mapping[str, str]  # keys "account", "address" and "lifecycle"
    footer_help: str
    # Date formatting (see ``format_date``). ``date_pattern`` uses {day},
    # {month} (a name from ``months``) and {year}; ``datetime_pattern`` uses
    # {date} and {time}. The defaults are English.
    months: tuple[str, ...] = (
        "January", "February", "March", "April", "May", "June", "July",
        "August", "September", "October", "November", "December",
    )
    date_pattern: str = "{day} {month} {year}"
    datetime_pattern: str = "{date}, {time} UTC"
    # Czech local time (see ``format_datetime_prague``); {tz} is CET or CEST.
    local_datetime_pattern: str = "{date}, {time} {tz}"
    # Stand-ins for a value the sign-in alert cannot fill (see sign_in_alerts).
    unknown_device: str = "Unknown device"
    unknown_country: str = "Unknown"
    # Stand-in for the refund sum when it is not known (see billing_withdrawal).
    refund_full_amount: str = "The full amount you paid"
    # Decimal separator of money amounts (see ``format_money``).
    decimal_separator: str = "."
    # Word before the operator's telephone number in the contract confirmation
    # (see ``billing_notices.operator_phone_fragment``).
    phone_label: str = "phone"


ENGLISH = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Confirm your e-mail for Portfyl",
            preheader="One click and your account is ready.",
            heading="Confirm your e-mail",
            paragraphs=(
                "Welcome to Portfyl! Confirm **{email}** to finish setting up your account.",
            ),
            button="Confirm e-mail",
            note="If you didn't create a Portfyl account, you can ignore this e-mail.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Reset your Portfyl password",
            preheader="Choose a new password. The link works for 1 hour.",
            heading="Reset your password",
            paragraphs=(
                "We got a request to reset the password for **{email}**. "
                "Choose a new one with the button below. The link works for 1 hour.",
            ),
            button="Choose a new password",
            note="If you didn't ask for this, you can ignore this e-mail. "
            "Your password stays the same.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="Your Portfyl password was changed",
            preheader="If that was you, there's nothing more to do.",
            heading="Your password was changed",
            paragraphs=(
                "The password for **{email}** was just changed. "
                "If that was you, there's nothing more to do.",
            ),
            facts=(("When", "{datetime}"),),
            button="That wasn't me",
            note="The button lets you reset the password right away. "
            "If it doesn't work, write to support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Your Portfyl account will be deleted on {date}",
            preheader="You can change your mind until then.",
            heading="Account deletion is scheduled",
            paragraphs=(
                "You asked us to delete your Portfyl account and all its data. "
                "You can change your mind until the date below.",
            ),
            facts=(("Account", "{email}"), ("We delete it on", "{date}")),
            button="Keep my account",
            note="If you didn't ask for this, cancel it with the button "
            "and change your password.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Your Portfyl account has been deleted",
            preheader="The last e-mail about this account.",
            heading="Your account is deleted",
            paragraphs=(
                "We deleted the account **{email}** and its data, as you asked. "
                "This is the last e-mail we send about it.",
                "You're welcome to come back and start a new one any time.",
            ),
            note="Questions about this? Write to support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="New sign-in to your Portfyl account",
            preheader="If that was you, there's nothing more to do.",
            heading="New sign-in to your account",
            paragraphs=("We noticed a new sign-in to your Portfyl account.",),
            facts=(
                ("Device", "{device}"),
                ("Country", "{country}"),
                ("When", "{datetime}"),
            ),
            button="Review your devices",
            note="Not you? Reset your password right away and sign out other devices.",
            link="Reset my password",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="We received your withdrawal from the Portfyl contract",
            preheader="Your subscription is cancelled and your payment is being refunded.",
            heading="Withdrawal confirmed",
            paragraphs=(
                "We received your withdrawal from the **{plan}** subscription contract "
                "for **{email}**. The subscription is cancelled and we asked the payment "
                "provider to refund the amount shown below: the full amount you paid. "
                "Nothing is retained.",
                "The money returns to your original payment method, usually within 5 to 10 "
                "business days. The payment provider sends its own receipt. Your workspace "
                "stays on the Free plan unless you deleted it as part of the withdrawal.",
            ),
            facts=(
                ("Contract", "Portfyl {plan}"),
                ("Ordered", "{order_date}"),
                ("Withdrawal received", "{datetime}"),
                ("Refund", "{amount}"),
            ),
            note="Questions about this? Write to support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="Your Portfyl payment failed",
            preheader="Update your payment method to keep your {plan} plan.",
            heading="We could not charge your payment method",
            paragraphs=(
                "The latest payment for your Portfyl **{plan}** plan did not go through. "
                "Your plan stays active until **{date}** while the payment provider tries again.",
                "To keep your plan, update your payment method before then. After that the "
                "workspace moves to the Free plan. Nothing is deleted.",
            ),
            button="Update payment method",
            note="Already fixed it? Then you can ignore this e-mail.",
            footer_reason="account",
        ),
        # Confirmation of the contract on a durable medium, sent BEFORE the paid
        # features are switched on (Directive 2011/83/EU art. 8(7); Terms 5.6).
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: confirmation of your contract",
            preheader="Price, renewal, the withdrawal button and the terms in one place.",
            heading="Your contract is confirmed",
            paragraphs=(
                "Thank you for subscribing to Portfyl **{plan}**. This e-mail confirms the "
                "contract for **{email}**. We send it before your paid features are switched on.",
                "Please keep it: it holds what the law asks us to confirm in writing. The seller is "
                "Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Czech Republic "
                "(support@portfyl.com{phone}). The payment receipt comes separately from our payment "
                "partner, Link (Stripe), which collects the payment.",
                "The Terms of Service in the version valid at your order are attached to this e-mail as a PDF.",
            ),
            facts=(
                ("Contract", "Portfyl {plan}"),
                ("Price per month, VAT included", "{price}"),
                ("Ordered", "{datetime}"),
                ("Renewal", "Every month, until you cancel"),
                ("Minimum term", "None"),
                ("Terms of Service", "Version {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Renewal and cancellation",
                    paragraphs=(
                        "The subscription renews automatically every month at the same price "
                        "until you cancel it. There is no minimum term. You can cancel at any time "
                        "on the Plans page with the “Cancel subscription” button; the cancellation "
                        "takes effect at the end of the month you have already paid for.",
                    ),
                ),
                EmailSection(
                    heading="Your right of withdrawal",
                    paragraphs=(
                        "As a consumer you can withdraw from this contract within 14 days of the "
                        "order, without giving a reason. The easiest way: open the Plans page and "
                        "press the **“Withdraw from the contract here”** button in the “Your "
                        "subscription” overview at the top of the page. It stays there for the whole "
                        "withdrawal period, even if you cancel the subscription meanwhile. You can "
                        "also withdraw by any clear statement sent to support@portfyl.com, for "
                        "example with the model form below.",
                        "You asked for the subscription to start immediately. If you withdraw within "
                        "the 14 days, we refund the full amount you paid, retaining nothing, to "
                        "your original payment method without undue delay, at the latest within "
                        "14 days of receiving your withdrawal.",
                        "You can also exercise your right of withdrawal online at {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="Your request to start immediately",
                    paragraphs=(
                        "Before you paid, you expressly asked us to start the subscription "
                        "immediately. If you withdraw within the 14 days, we refund the full amount "
                        "you paid. We recorded this request on **{consent_datetime}** (wording "
                        "version {consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Model withdrawal form",
                    paragraphs=(
                        "Complete and return this form only if you wish to withdraw from the "
                        "contract. Using it is not obligatory.",
                    ),
                    lines=(
                        "To: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Czech Republic, "
                        "e-mail support@portfyl.com",
                        "I hereby give notice that I withdraw from my contract for the provision "
                        "of the following service: paid subscription to the Portfyl service "
                        "(plan: {plan})",
                        "Ordered on: {order_date}",
                        "Name of consumer: ……………",
                        "Address of consumer: ……………",
                        "Portfyl account e-mail (optional): {email}",
                        "Date: ……………",
                        "Signature of consumer (only if this form is notified on paper): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Open the Plans page",
            note="The Terms of Service in the version valid at your order (version "
            "{terms_version}) apply to this contract. Questions? Write to support@portfyl.com.",
            link="Read the Terms of Service",
            footer_reason="account",
        ),
        # The 14-day grace period after a failed payment is over: back on Free.
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Your Portfyl plan moved to Free",
            preheader="The payment failed. Your data stays.",
            heading="Payment failed, your account moved to Free",
            paragraphs=(
                "The payment for your Portfyl **{plan}** plan did not go through, even after the payment provider's retries. The 14-day grace period ended on **{date}**, so the workspace of **{email}** is now on the Free plan.",
                "Your data stays: portfolios, transactions and imports are not deleted. Only the features of the paid plan are switched off.",
                "To get your plan back, choose it again on the Plans page and pay with a working payment method.",
            ),
            button="Restore my plan",
            note="Questions? Write to support@portfyl.com.",
            footer_reason="account",
        ),
        # Statement of reasons for a restriction (Digital Services Act art. 17;
        # Terms 10.3 and 15.2). ``{reason}`` is written by the operator.
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Your Portfyl account has been restricted",
            preheader="Why we did it and how you can object.",
            heading="Your account has been restricted",
            paragraphs=(
                "On **{date}** we blocked the Portfyl account **{email}**. You can no longer sign in "
                "and your active sessions were ended. We have not deleted your data because of this.",
                "**Facts and reasons:** {reason}",
                "**Legal ground:** Section 15.2 of the Terms of Service, together with Section 10 "
                "where you broke the rules of use, or a security or legal need. A person made this "
                "decision; it was not taken by automated means.",
            ),
            bullets=(
                "**Object to the decision:** write to support@portfyl.com and tell us why you think "
                "it is wrong. We review every objection and answer without undue delay.",
                "**Other ways:** you can also turn to an out-of-court dispute settlement body or to a "
                "court. These routes stay open to you whatever we decide.",
                "**Your data:** you can ask us for an export of your data (Section 8.6 of the Terms).",
            ),
            note="Questions about this? Write to support@portfyl.com.",
            footer_reason="account",
        ),
        # Optional lifecycle e-mails (roadmap 192). The button is the app, the text
        # link is the one-click unsubscribe page; both URLs come from the caller.
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Three tips to get started with Portfyl",
            preheader="Import, allocation and dividends in a few minutes.",
            heading="Welcome to Portfyl",
            paragraphs=("Thanks for signing up. Three small tips to get the most out of Portfyl:",),
            bullets=(
                "**Import your history.** Upload an export from your broker on the Import page. "
                "You see a preview before anything is saved.",
                "**Check your allocation.** The Allocation page shows how your portfolio is split.",
                "**Follow your dividends.** The Dividends page lists what you received and what is coming.",
            ),
            button="Open Portfyl",
            note="You get this e-mail only because you chose to receive tips from Portfyl.",
            link="Unsubscribe from these e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Your Portfyl portfolio is still empty",
            preheader="Importing takes about a minute.",
            heading="Ready to see your portfolio?",
            paragraphs=(
                "You signed up a few days ago, but your workspace has no transactions yet. "
                "Importing takes about a minute: download your history from your broker and upload it "
                "on the Import page. You see a preview before anything is saved.",
                "No file at hand? You can look around with demo data first.",
            ),
            button="Import my transactions",
            note="You get this e-mail only because you chose to receive tips from Portfyl.",
            link="Unsubscribe from these e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="Your Portfyl Pro trial ends on {date}",
            preheader="Choose a plan to keep the Pro features.",
            heading="Your Pro trial ends soon",
            paragraphs=(
                "Your free Pro trial ends on **{date}**. After that your workspace moves to the Free "
                "plan. Nothing is deleted.",
                "To keep the Pro features, choose a plan before then. The trial needs no card, so "
                "you will not be charged if you do nothing.",
            ),
            button="See plans",
            note="You get this e-mail only because you chose to receive reminders from Portfyl.",
            link="Unsubscribe from these e-mails",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "You got this e-mail because it is about your Portfyl account.",
        "address": "You got this e-mail because someone entered this address at Portfyl.",
        "lifecycle": "You chose to get tips and reminders from Portfyl (Jakub Zoubek, Brusinková 1983, "
        "252 28 Černošice, Czech Republic). You can stop them any time with the unsubscribe link above.",
    },
    footer_help="Need help? support@portfyl.com",
)


def normalize_language(code: object) -> str:
    """Map any input to a supported language code; never raises.

    ``"CS"`` and ``"cs-CZ"`` give ``"cs"``; anything unknown gives ``"en"``.
    """
    if not isinstance(code, str):
        return SOURCE_LANGUAGE
    base = code.strip().lower().split("-", 1)[0]
    return base if base in LANGUAGES else SOURCE_LANGUAGE


def locale_for(lang: str) -> Locale:
    """The copy of ``lang``; English when it is English or not available yet."""
    code = normalize_language(lang)
    if code == SOURCE_LANGUAGE:
        return ENGLISH
    module_name = f"emails.locales.{code}"
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        # Only a missing locale (or the locales package itself) falls back; a
        # broken import inside an existing locale module must stay visible.
        if exc.name in (module_name, "emails.locales"):
            return ENGLISH
        raise
    return module.LOCALE


def _utc(value: date | datetime) -> date | datetime:
    if isinstance(value, datetime):
        # A naive datetime is taken as UTC (every Portfyl timestamp is).
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    return value


def format_date(value: date | datetime, lang: str) -> str:
    """``16 November 2026`` in the language's own pattern; a datetime is
    shown as its UTC calendar date."""
    locale = locale_for(lang)
    value = _utc(value)
    return locale.date_pattern.format(
        day=value.day, month=locale.months[value.month - 1], year=value.year
    )


def format_datetime(value: datetime, lang: str) -> str:
    """``16 November 2026, 14:05 UTC`` in the language's own pattern."""
    locale = locale_for(lang)
    value = _utc(value)
    return locale.datetime_pattern.format(
        date=format_date(value, lang), time=f"{value.hour:02d}:{value.minute:02d}"
    )


PRAGUE = ZoneInfo("Europe/Prague")


def format_date_prague(value: datetime, lang: str) -> str:
    """The calendar date of ``value`` in Czech local time (Europe/Prague)."""
    locale = locale_for(lang)
    local = _utc(value).astimezone(PRAGUE)
    return locale.date_pattern.format(
        day=local.day, month=locale.months[local.month - 1], year=local.year
    )


def format_datetime_prague(value: datetime, lang: str) -> str:
    """``16 November 2026, 15:05 CET``: date and time in Czech local time, with
    the zone abbreviation, so a legally relevant receipt time is unambiguous."""
    locale = locale_for(lang)
    local = _utc(value).astimezone(PRAGUE)
    return locale.local_datetime_pattern.format(
        date=format_date_prague(value, lang),
        time=f"{local.hour:02d}:{local.minute:02d}",
        tz=local.tzname(),
    )


def format_money(cents: int, currency: str, lang: str) -> str:
    """``5.99 EUR`` (``5,99 EUR`` where the language uses a decimal comma)."""
    locale = locale_for(lang)
    whole, fraction = divmod(abs(int(cents)), 100)
    sign = "-" if int(cents) < 0 else ""
    return f"{sign}{whole}{locale.decimal_separator}{fraction:02d} {str(currency).upper()}"
