"""German e-mail copy (formal address, "E-Mail" as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Bestätigen Sie Ihre E-Mail für Portfyl",
            preheader="Ein Klick, und Ihr Konto ist startklar.",
            heading="Bestätigen Sie Ihre E-Mail",
            paragraphs=(
                "Willkommen bei Portfyl! Bestätigen Sie **{email}**, "
                "um die Einrichtung Ihres Kontos abzuschließen.",
            ),
            button="E-Mail bestätigen",
            note="Wenn Sie kein Portfyl-Konto erstellt haben, "
            "können Sie diese E-Mail ignorieren.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Setzen Sie Ihr Portfyl-Passwort zurück",
            preheader="Wählen Sie ein neues Passwort. Der Link gilt 1 Stunde.",
            heading="Passwort zurücksetzen",
            paragraphs=(
                "Wir haben eine Anfrage erhalten, das Passwort für **{email}** "
                "zurückzusetzen. Wählen Sie mit der Schaltfläche unten ein neues. "
                "Der Link gilt 1 Stunde.",
            ),
            button="Neues Passwort wählen",
            note="Wenn Sie das nicht angefordert haben, können Sie diese E-Mail "
            "ignorieren. Ihr Passwort bleibt unverändert.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="Ihr Portfyl-Passwort wurde geändert",
            preheader="Wenn Sie das waren, müssen Sie nichts weiter tun.",
            heading="Ihr Passwort wurde geändert",
            paragraphs=(
                "Das Passwort für **{email}** wurde gerade geändert. Wenn Sie das waren, müssen Sie nichts weiter tun.",
            ),
            facts=(("Wann", "{datetime}"),),
            button="Das war ich nicht",
            note="Mit der Schaltfläche können Sie das Passwort sofort zurücksetzen. Falls das nicht klappt, schreiben Sie an support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Ihr Portfyl-Konto wird am {date} gelöscht",
            preheader="Bis dahin können Sie es sich anders überlegen.",
            heading="Die Kontolöschung ist geplant",
            paragraphs=(
                "Sie haben uns gebeten, Ihr Portfyl-Konto und alle Daten zu löschen. Bis zum unten genannten Datum können Sie es sich anders überlegen.",
            ),
            facts=(("Konto", "{email}"), ("Wir löschen es am", "{date}")),
            button="Konto behalten",
            note="Wenn Sie das nicht angefordert haben, brechen Sie die Löschung mit der Schaltfläche ab und ändern Sie Ihr Passwort.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Ihr Portfyl-Konto wurde gelöscht",
            preheader="Die letzte E-Mail zu diesem Konto.",
            heading="Ihr Konto ist gelöscht",
            paragraphs=(
                "Wir haben das Konto **{email}** und seine Daten auf Ihren Wunsch gelöscht. Das ist die letzte E-Mail, die wir dazu senden.",
                "Sie können jederzeit zurückkommen und ein neues Konto anlegen.",
            ),
            note="Fragen dazu? Schreiben Sie an support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Neue Anmeldung bei Ihrem Portfyl-Konto",
            preheader="Wenn Sie das waren, müssen Sie nichts weiter tun.",
            heading="Neue Anmeldung bei Ihrem Konto",
            paragraphs=("Wir haben eine neue Anmeldung bei Ihrem Portfyl-Konto bemerkt.",),
            facts=(
                ("Gerät", "{device}"),
                ("Land", "{country}"),
                ("Wann", "{datetime}"),
            ),
            button="Ihre Geräte prüfen",
            note="Das waren nicht Sie? Setzen Sie Ihr Passwort sofort zurück und melden Sie andere Geräte ab.",
            link="Passwort zurücksetzen",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="Wir haben Ihren Widerruf des Portfyl-Vertrags erhalten",
            preheader="Ihr Abonnement ist beendet und die Zahlung wird erstattet.",
            heading="Widerruf bestätigt",
            paragraphs=(
                "Wir haben Ihren Widerruf des Abonnementvertrags **{plan}** für **{email}** erhalten. Das Abonnement ist beendet, und wir haben den Zahlungsanbieter gebeten, den unten genannten Betrag zu erstatten, also alles, was Sie gezahlt haben, abzüglich eines anteiligen Betrags für die Zeit, in der Sie das Abonnement genutzt haben (Abschnitt 6.3 der Bedingungen).",
                "Das Geld geht auf Ihr ursprüngliches Zahlungsmittel zurück, in der Regel innerhalb von 5 bis 10 Werktagen. Der Zahlungsanbieter sendet einen eigenen Beleg. Ihr Arbeitsbereich bleibt im Tarif Free bestehen, sofern Sie ihn nicht im Zuge des Widerrufs gelöscht haben.",
            ),
            facts=(("Vertrag", "Portfyl {plan}"), ("Bestellt am", "{order_date}"), ("Widerruf eingegangen", "{datetime}"), ("Erstattung", "{amount}"), ("Einbehalten für die Nutzungszeit", "{retained}")),
            note="Fragen dazu? Schreiben Sie an support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="Ihre Zahlung für Portfyl ist fehlgeschlagen",
            preheader="Aktualisieren Sie Ihr Zahlungsmittel, um Ihren Tarif {plan} zu behalten.",
            heading="Wir konnten Ihr Zahlungsmittel nicht belasten",
            paragraphs=(
                "Die letzte Zahlung für Ihren Portfyl-Tarif **{plan}** ist nicht durchgegangen. Ihr Tarif bleibt bis **{date}** aktiv, während der Zahlungsanbieter es erneut versucht.",
                "Um Ihren Tarif zu behalten, aktualisieren Sie bis dahin Ihr Zahlungsmittel. Danach wechselt der Arbeitsbereich zum Tarif Free. Nichts wird gelöscht.",
            ),
            button="Zahlungsmittel aktualisieren",
            note="Schon erledigt? Dann können Sie diese E-Mail ignorieren.",
            footer_reason="account",
        ),
    },
    footer_reasons={
        "account": "Sie erhalten diese E-Mail, weil sie Ihr Portfyl-Konto betrifft.",
        "address": "Sie erhalten diese E-Mail, weil jemand diese Adresse bei Portfyl eingegeben hat.",
    },
    footer_help="Brauchen Sie Hilfe? support@portfyl.com",
    unknown_device="Unbekanntes Gerät",
    unknown_country="Unbekannt",
    refund_full_amount="Der gesamte gezahlte Betrag",
    decimal_separator=",",
    months=(
        "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember",
    ),
    date_pattern="{day}. {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
