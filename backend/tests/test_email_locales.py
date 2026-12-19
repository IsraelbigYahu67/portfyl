import re
import pytest
from emails.catalog import ENGLISH, EmailKind, LANGUAGES, locale_for
from emails.render import render

PLACEHOLDER = re.compile(r"\{(\w+)\}")

def _shape(content):
    section_texts = [text for s in content.sections
                     for text in (s.heading, *s.paragraphs, *s.lines)]
    texts = [content.subject, content.preheader, content.heading, *content.paragraphs,
             *content.bullets, *(v for _, v in content.facts), content.note, *section_texts]
    return (len(content.paragraphs), len(content.bullets), len(content.facts),
            tuple((len(s.paragraphs), len(s.lines), s.boxed) for s in content.sections),
            content.button is None, content.link is None, content.footer_reason,
            sorted(set(PLACEHOLDER.findall(" ".join(texts)))),
            sum(t.count("**") for t in texts))

@pytest.mark.parametrize("lang", [code for code in LANGUAGES if code != "en"])
def test_locale_matches_english(lang):
    locale = locale_for(lang)
    assert locale is not ENGLISH
    assert set(locale.messages) == set(EmailKind)
    assert set(locale.footer_reasons) == {"account", "address", "lifecycle"}
    for kind in EmailKind:
        assert _shape(locale.messages[kind]) == _shape(ENGLISH.messages[kind])
        assert locale.messages[kind].subject != ENGLISH.messages[kind].subject

PARAMS = {"email": "jana@example.com", "date": "16 Dec 2026", "datetime": "16 Nov 2026, 14:05 UTC",
          "device": "Chrome on Windows", "country": "DE", "plan": "Investor", "amount": "5.99 EUR",
          "order_date": "2 Nov 2026", "price": "5.99 EUR",
          "terms_version": "2026-11-24", "consent_datetime": "2 Nov 2026, 10:15 CET",
          "consent_version": "2026-12-07", "reason": "Repeated automated scraping",
          "phone": ", tel. +420 123 456 789", "withdrawal_url": "https://app.portfyl.com/pricing"}

@pytest.mark.parametrize("lang", LANGUAGES)
@pytest.mark.parametrize("kind", list(EmailKind))
def test_every_language_renders(lang, kind):
    mail = render(kind, lang, params=PARAMS, action_url="https://app.portfyl.com/auth/action?x=1",
                  link_url="https://app.portfyl.com/forgot-password")
    assert f'lang="{lang}"' in mail.html and "Portfyl" in mail.subject
    assert "{" not in mail.html and "{" not in mail.text and "**" not in mail.text
    assert "support@portfyl.com" in mail.text

@pytest.mark.parametrize("lang", LANGUAGES)
def test_wave2_values_are_filled_in(lang):
    changed = render(EmailKind.PASSWORD_CHANGED, lang, params=PARAMS, action_url="https://x.test/forgot")
    assert "jana@example.com" in changed.text and PARAMS["datetime"] in changed.text
    scheduled = render(EmailKind.ACCOUNT_DELETION_SCHEDULED, lang, params=PARAMS, action_url="https://x.test/s")
    assert PARAMS["date"] in scheduled.subject and PARAMS["date"] in scheduled.text
    assert "jana@example.com" in scheduled.text
    deleted = render(EmailKind.ACCOUNT_DELETED, lang, params=PARAMS)
    assert "jana@example.com" in deleted.text

@pytest.mark.parametrize("lang", LANGUAGES)
def test_wave2_buttons_and_footer(lang):
    messages = locale_for(lang).messages
    assert messages[EmailKind.PASSWORD_CHANGED].button
    assert messages[EmailKind.ACCOUNT_DELETION_SCHEDULED].button
    assert messages[EmailKind.ACCOUNT_DELETED].button is None
    for kind in (EmailKind.PASSWORD_CHANGED, EmailKind.ACCOUNT_DELETION_SCHEDULED, EmailKind.ACCOUNT_DELETED):
        assert messages[kind].footer_reason == "account"

@pytest.mark.parametrize("lang", [code for code in LANGUAGES if code != "en"])
def test_sign_in_alert_fallbacks_are_translated(lang):
    locale = locale_for(lang)
    assert locale.unknown_device != ENGLISH.unknown_device
    assert locale.unknown_country != ENGLISH.unknown_country

@pytest.mark.parametrize("lang", [code for code in LANGUAGES if code != "en"])
def test_date_settings_are_complete(lang):
    locale = locale_for(lang)
    assert len(locale.months) == 12 and len(set(locale.months)) == 12
    assert locale.months != ENGLISH.months
    assert {"{day}", "{month}", "{year}"} <= {m for m in re.findall(r"\{\w+\}", locale.date_pattern)}
    assert "{date}" in locale.datetime_pattern and "{time}" in locale.datetime_pattern

def test_czech_wave2_copy_is_the_reviewed_one():
    cs = locale_for("cs").messages
    assert cs[EmailKind.PASSWORD_CHANGED].button == "To jsem nebyl/a já"
    assert cs[EmailKind.ACCOUNT_DELETION_SCHEDULED].subject == "Váš účet Portfyl bude smazán {date}"
    assert cs[EmailKind.ACCOUNT_DELETION_SCHEDULED].facts == (("Účet", "{email}"), ("Smažeme ho", "{date}"))
    assert cs[EmailKind.ACCOUNT_DELETED].paragraphs[1] == "Kdykoli se můžete vrátit a založit si nový."

def test_czech_copy_is_the_reviewed_one():
    cs = locale_for("cs").messages
    assert cs[EmailKind.VERIFY_EMAIL].subject == "Potvrďte svůj e-mail pro Portfyl"
    assert cs[EmailKind.PASSWORD_RESET].button == "Nastavit nové heslo"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_billing_notices_are_filled_in(lang):
    withdrawal = render(EmailKind.WITHDRAWAL_CONFIRMED, lang, params=PARAMS)
    assert "Investor" in withdrawal.text and "5.99 EUR" in withdrawal.text
    assert PARAMS["datetime"] in withdrawal.text and "jana@example.com" in withdrawal.text
    assert PARAMS["order_date"] in withdrawal.text  # the contract's order date (s. 1830a)
    # Full refund inside the 14 days: nothing is retained, so no retained line, and a
    # leftover "retained" param from an older caller is ignored, not an error.
    assert "{retained}" not in withdrawal.text
    leftover = render(EmailKind.WITHDRAWAL_CONFIRMED, lang, params={**PARAMS, "retained": "1.49 EUR"})
    assert "1.49 EUR" not in leftover.text and leftover.text == withdrawal.text
    failed = render(EmailKind.PAYMENT_FAILED, lang, params=PARAMS, action_url="https://x.test/pricing")
    assert "Investor" in failed.text and PARAMS["date"] in failed.text
    assert "https://x.test/pricing" in failed.html
    messages = locale_for(lang).messages
    assert messages[EmailKind.WITHDRAWAL_CONFIRMED].button is None
    assert messages[EmailKind.PAYMENT_FAILED].button

@pytest.mark.parametrize("lang", [code for code in LANGUAGES if code != "en"])
def test_refund_fallback_is_translated(lang):
    assert locale_for(lang).refund_full_amount != ENGLISH.refund_full_amount

def test_format_money_uses_the_languages_decimal_separator():
    from emails.catalog import format_money
    assert format_money(599, "eur", "en") == "5.99 EUR"
    assert format_money(599, "eur", "cs") == "5,99 EUR"
    assert format_money(5, "eur", "de") == "0,05 EUR"
