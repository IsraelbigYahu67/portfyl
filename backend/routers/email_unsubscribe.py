"""One-click unsubscribe from the optional lifecycle e-mails (cloud only).

Public on purpose: it works without a session, a cookie or a CSRF token, because
the signed token in the link (``lifecycle_emails.verify_unsubscribe_token``) is
the credential and names exactly one user. ``GET`` only shows a page with a
button (a mail client that pre-fetches links therefore unsubscribes nobody);
``POST`` to the same URL, from that button or from a mail client's RFC 8058
``List-Unsubscribe=One-Click`` request, switches the e-mails off for the user in
the token. A bad token, an unknown user and a repeated unsubscribe all answer
exactly the same way, so the page never reveals whether an address exists.

Plain ``def`` handlers (threadpool). No address, token or user id is logged.
"""

from __future__ import annotations

import logging
from html import escape
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from database import get_db
from emails.catalog import LANGUAGES, normalize_language
from lifecycle_emails import UNSUBSCRIBE_PATH, unsubscribe_user, verify_unsubscribe_token

log = logging.getLogger("portfyl.email_unsubscribe")

router = APIRouter(prefix="/email", tags=["email"], include_in_schema=False)

# language -> (title, question, button, done title, done text)
_TEXTS: dict[str, tuple[str, str, str, str, str]] = {
    "en": ("Unsubscribe", "Stop tips and reminders from Portfyl?", "Unsubscribe",
           "You are unsubscribed",
           "You will not get tips and reminders from Portfyl any more. E-mails about your account, "
           "security and billing still reach you because they are part of the service."),
    "cs": ("Odhlášení", "Přestat dostávat tipy a upozornění od Portfylu?", "Odhlásit",
           "Odhlášeno",
           "Tipy a upozornění od Portfylu už nebudete dostávat. E-maily o účtu, zabezpečení a platbách "
           "vám dál chodí, protože patří ke službě."),
    "de": ("Abmelden", "Keine Tipps und Erinnerungen von Portfyl mehr erhalten?", "Abmelden",
           "Sie sind abgemeldet",
           "Sie erhalten keine Tipps und Erinnerungen von Portfyl mehr. E-Mails zu Ihrem Konto, zur "
           "Sicherheit und zur Zahlung erhalten Sie weiterhin, da sie zum Dienst gehören."),
    "fr": ("Se désabonner", "Ne plus recevoir les conseils et rappels de Portfyl ?", "Se désabonner",
           "Vous êtes désabonné(e)",
           "Vous ne recevrez plus les conseils et rappels de Portfyl. Les e-mails sur votre compte, la "
           "sécurité et la facturation continuent d'arriver, car ils font partie du service."),
    "es": ("Darse de baja", "¿Dejar de recibir consejos y recordatorios de Portfyl?", "Darme de baja",
           "Te has dado de baja",
           "Ya no recibirás consejos ni recordatorios de Portfyl. Los correos sobre tu cuenta, la "
           "seguridad y los pagos seguirán llegando porque forman parte del servicio."),
    "it": ("Annulla l'iscrizione", "Non ricevere più consigli e promemoria da Portfyl?", "Annulla l'iscrizione",
           "Iscrizione annullata",
           "Non riceverai più consigli e promemoria da Portfyl. Le e-mail su account, sicurezza e "
           "pagamenti continueranno ad arrivare perché fanno parte del servizio."),
    "pt": ("Cancelar subscrição", "Deixar de receber dicas e lembretes do Portfyl?", "Cancelar subscrição",
           "Subscrição cancelada",
           "Já não receberá dicas e lembretes do Portfyl. Os e-mails sobre a conta, a segurança e os "
           "pagamentos continuam a chegar, porque fazem parte do serviço."),
    "pl": ("Wypisz się", "Przestać otrzymywać wskazówki i przypomnienia od Portfyl?", "Wypisz mnie",
           "Wypisano",
           "Nie będziesz już otrzymywać wskazówek i przypomnień od Portfyl. E-maile dotyczące konta, "
           "bezpieczeństwa i płatności nadal do Ciebie dotrą, bo są częścią usługi."),
    "nl": ("Afmelden", "Geen tips en herinneringen van Portfyl meer ontvangen?", "Afmelden",
           "Je bent afgemeld",
           "Je krijgt geen tips en herinneringen van Portfyl meer. E-mails over je account, "
           "beveiliging en betalingen blijf je ontvangen, omdat ze bij de dienst horen."),
}
assert set(_TEXTS) == set(LANGUAGES)

_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex, nofollow",
}


def _language(request: Request, lang: str | None) -> str:
    if lang:
        return normalize_language(lang)
    header = request.headers.get("accept-language", "")
    first = header.split(",", 1)[0].strip()
    return normalize_language(first)


def _page(lang: str, heading: str, body: str, form: str = "") -> HTMLResponse:
    html = (
        f'<!DOCTYPE html><html lang="{escape(lang)}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex">'
        f"<title>{escape(heading)} - Portfyl</title></head>"
        '<body style="margin:0;background:#F3E8DA;color:#3A352C;'
        'font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;">'
        '<main style="max-width:460px;margin:48px auto;padding:28px;background:#FDF9F3;border-radius:20px;">'
        f'<h1 style="font-size:22px;margin:0 0 16px;">{escape(heading)}</h1>'
        f'<p style="font-size:15px;line-height:1.6;margin:0 0 20px;">{escape(body)}</p>'
        f"{form}"
        '<p style="font-size:12px;color:#6B6353;margin:24px 0 0;">Portfyl &middot; portfyl.com</p>'
        "</main></body></html>"
    )
    return HTMLResponse(html, headers=_HEADERS)


@router.get("/unsubscribe", response_class=HTMLResponse)
def unsubscribe_page(
    request: Request,
    token: str = Query(default="", max_length=300),
    lang: str | None = Query(default=None, max_length=16),
) -> HTMLResponse:
    """Shows the confirmation button. Changes nothing, whatever the token."""
    code = _language(request, lang)
    _title, question, button, _done_title, _done = _TEXTS[code]
    action = f"{UNSUBSCRIBE_PATH}?token={quote(token, safe='')}&lang={code}"
    form = (
        f'<form method="post" action="{escape(action, quote=True)}">'
        '<button type="submit" style="background:#6D7048;color:#FFFFFF;border:0;border-radius:999px;'
        f'padding:13px 28px;font-size:15px;font-weight:600;cursor:pointer;">{escape(button)}</button>'
        "</form>"
    )
    return _page(code, _title, question, form)


@router.post("/unsubscribe", response_class=HTMLResponse)
def unsubscribe(
    request: Request,
    token: str = Query(default="", max_length=300),
    lang: str | None = Query(default=None, max_length=16),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Switch the lifecycle e-mails off for the user the token names."""
    code = _language(request, lang)
    _title, _question, _button, done_title, done_text = _TEXTS[code]
    user_id = verify_unsubscribe_token(token)
    if user_id is not None:
        try:
            if unsubscribe_user(db, user_id):
                db.commit()
                log.info("email_unsubscribe outcome=unsubscribed")
        except Exception as exc:  # noqa: BLE001 - the answer must not depend on the account
            db.rollback()
            log.error("email_unsubscribe outcome=failed error=%s", type(exc).__name__)
    return _page(code, done_title, done_text)
