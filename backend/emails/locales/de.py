"""German e-mail copy (formal address, "E-Mail" as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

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
                "Wir haben Ihren Widerruf des Abonnementvertrags **{plan}** für **{email}** erhalten. Das Abonnement ist beendet, und wir haben den Zahlungsanbieter gebeten, den unten genannten Betrag zu erstatten, also den vollen Betrag, den Sie gezahlt haben. Es wird nichts einbehalten.",
                "Das Geld geht auf Ihr ursprüngliches Zahlungsmittel zurück, in der Regel innerhalb von 5 bis 10 Werktagen. Der Zahlungsanbieter sendet einen eigenen Beleg. Ihr Arbeitsbereich bleibt im Tarif Free bestehen, sofern Sie ihn nicht im Zuge des Widerrufs gelöscht haben.",
            ),
            facts=(("Vertrag", "Portfyl {plan}"), ("Bestellt am", "{order_date}"), ("Widerruf eingegangen", "{datetime}"), ("Erstattung", "{amount}")),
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
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: Bestätigung Ihres Vertrags",
            preheader="Preis, Verlängerung, Widerrufsbutton und Bedingungen an einem Ort.",
            heading="Ihr Vertrag ist bestätigt",
            paragraphs=(
                "Vielen Dank für Ihr Abo von Portfyl **{plan}**. Diese E-Mail bestätigt den Vertrag "
                "für **{email}**. Wir senden sie, bevor Ihre kostenpflichtigen Funktionen freigeschaltet werden.",
                "Bitte bewahren Sie sie auf: Sie enthält, was wir Ihnen nach dem Gesetz schriftlich "
                "bestätigen müssen. Verkäufer ist Jakub Zoubek, Brusinková 1983, 252 28 Černošice, "
                "Tschechische Republik (support@portfyl.com{phone}). Den Zahlungsbeleg erhalten Sie gesondert "
                "von unserem Zahlungspartner Link (Stripe), der die Zahlung einzieht.",
                "Die Nutzungsbedingungen in der bei Ihrer Bestellung gültigen Fassung sind dieser E-Mail als PDF in englischer Sprache beigefügt.",
            ),
            facts=(
                ("Vertrag", "Portfyl {plan}"),
                ("Preis pro Monat, inkl. MwSt.", "{price}"),
                ("Bestellt am", "{datetime}"),
                ("Verlängerung", "Jeden Monat, bis Sie kündigen"),
                ("Mindestlaufzeit", "Keine"),
                ("Nutzungsbedingungen", "Version {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Verlängerung und Kündigung",
                    paragraphs=(
                        "Das Abo verlängert sich jeden Monat automatisch zum gleichen Preis, bis Sie "
                        "es kündigen. Es gibt keine Mindestlaufzeit. Sie können jederzeit auf der Seite "
                        "Tarife mit der Schaltfläche „Abo kündigen“ kündigen; die Kündigung wirkt zum "
                        "Ende des Monats, den Sie bereits bezahlt haben.",
                    ),
                ),
                EmailSection(
                    heading="Ihr Widerrufsrecht",
                    paragraphs=(
                        "Als Verbraucher können Sie innerhalb von 14 Tagen nach der Bestellung ohne "
                        "Angabe von Gründen den Vertrag widerrufen. Am einfachsten: Öffnen Sie die "
                        "Seite Tarife und klicken Sie oben in der Übersicht „Ihr Abo“ auf die "
                        "Schaltfläche **„Vertrag hier widerrufen“**. Sie bleibt während der "
                        "gesamten Widerrufsfrist dort, auch wenn Sie das Abo zwischenzeitlich kündigen. "
                        "Sie können auch mit jeder eindeutigen Erklärung an support@portfyl.com "
                        "widerrufen, zum Beispiel mit dem untenstehenden Muster-Widerrufsformular.",
                        "Sie haben verlangt, dass das Abo sofort beginnt. Wenn Sie innerhalb der 14 Tage "
                        "widerrufen, erstatten wir Ihnen den vollen gezahlten Betrag, ohne etwas einzubehalten, "
                        "unverzüglich, spätestens binnen 14 Tagen nach Eingang Ihres Widerrufs, auf das "
                        "ursprüngliche Zahlungsmittel.",
                        "Sie können Ihr Widerrufsrecht auch online unter {withdrawal_url} ausüben.",
                    ),
                ),
                EmailSection(
                    heading="Ihr Verlangen nach sofortigem Beginn",
                    paragraphs=(
                        "Vor Ihrer Zahlung haben Sie ausdrücklich verlangt, dass das Abo sofort beginnt. Wenn "
                        "Sie innerhalb der 14 Tage widerrufen, erstatten wir Ihnen den vollen gezahlten Betrag. "
                        "Wir haben dieses Verlangen am **{consent_datetime}** erfasst (Textversion "
                        "{consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Muster-Widerrufsformular",
                    paragraphs=(
                        "Wenn Sie den Vertrag widerrufen wollen, dann füllen Sie bitte dieses Formular "
                        "aus und senden Sie es zurück. Die Verwendung des Formulars ist nicht "
                        "vorgeschrieben.",
                    ),
                    lines=(
                        "An: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Tschechische Republik, "
                        "E-Mail support@portfyl.com",
                        "Hiermit widerrufe ich den von mir abgeschlossenen Vertrag über die Erbringung "
                        "der folgenden Dienstleistung: kostenpflichtiges Abo des Dienstes Portfyl "
                        "(Tarif: {plan})",
                        "Bestellt am: {order_date}",
                        "Name des Verbrauchers: ……………",
                        "Anschrift des Verbrauchers: ……………",
                        "E-Mail des Portfyl-Kontos (optional): {email}",
                        "Datum: ……………",
                        "Unterschrift des Verbrauchers (nur bei Mitteilung auf Papier): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Seite Tarife öffnen",
            note="Für diesen Vertrag gelten die Nutzungsbedingungen in der bei Ihrer Bestellung gültigen "
            "Fassung (Version {terms_version}). Fragen? Schreiben Sie an support@portfyl.com.",
            link="Nutzungsbedingungen lesen",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Ihr Portfyl-Tarif wurde auf Free umgestellt",
            preheader="Die Zahlung ist fehlgeschlagen. Ihre Daten bleiben erhalten.",
            heading="Zahlung fehlgeschlagen, Konto auf Free umgestellt",
            paragraphs=(
                "Die Zahlung für Ihren Portfyl-Tarif **{plan}** ist auch nach den erneuten Versuchen des Zahlungsanbieters nicht durchgegangen. Die Nachfrist endete am **{date}**; deshalb läuft der Arbeitsbereich für **{email}** jetzt im Tarif Free.",
                "Ihre Daten bleiben erhalten: Portfolios, Transaktionen und Importe werden nicht gelöscht. Abgeschaltet sind nur die Funktionen des kostenpflichtigen Tarifs.",
                "Um Ihren Tarif zurückzuholen, wählen Sie ihn auf der Seite Tarife erneut aus und zahlen Sie mit einem funktionierenden Zahlungsmittel.",
            ),
            button="Tarif wiederherstellen",
            note="Fragen? Schreiben Sie an support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Ihr Portfyl-Konto wurde eingeschränkt",
            preheader="Warum wir das getan haben und wie Sie Einspruch einlegen können.",
            heading="Ihr Konto wurde eingeschränkt",
            paragraphs=(
                "Am **{date}** haben wir das Portfyl-Konto **{email}** gesperrt. Sie können sich nicht "
                "mehr anmelden, und Ihre aktiven Sitzungen wurden beendet. Ihre Daten haben wir deshalb "
                "nicht gelöscht.",
                "**Tatsachen und Gründe:** {reason}",
                "**Rechtsgrundlage:** Art. 15.2 der Nutzungsbedingungen, gegebenenfalls zusammen mit "
                "Art. 10, wenn Sie gegen die Nutzungsregeln verstoßen haben, oder ein Sicherheits- oder "
                "gesetzliches Erfordernis. Die Entscheidung hat ein Mensch getroffen; sie erfolgte nicht "
                "automatisiert.",
            ),
            bullets=(
                "**Einspruch einlegen:** Schreiben Sie an support@portfyl.com und erklären Sie, warum "
                "die Entscheidung Ihrer Meinung nach falsch ist. Wir prüfen jeden Einspruch und "
                "antworten unverzüglich.",
                "**Weitere Möglichkeiten:** Sie können sich auch an eine außergerichtliche "
                "Streitbeilegungsstelle oder an ein Gericht wenden. Diese Wege stehen Ihnen offen, "
                "wie auch immer wir entscheiden.",
                "**Ihre Daten:** Sie können einen Export Ihrer Daten bei uns anfordern "
                "(Art. 8.6 der Bedingungen).",
            ),
            note="Fragen dazu? Schreiben Sie an support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Drei Tipps für Ihren Start mit Portfyl",
            preheader="Import, Allokation und Dividenden in wenigen Minuten.",
            heading="Willkommen bei Portfyl",
            paragraphs=("Danke für Ihre Registrierung. Drei kleine Tipps, wie Sie das Beste aus Portfyl herausholen:",),
            bullets=(
                "**Importieren Sie Ihre Historie.** Laden Sie auf der Seite Import einen Export Ihres "
                "Brokers hoch. Vor dem Speichern sehen Sie eine Vorschau.",
                "**Prüfen Sie Ihre Allokation.** Die Seite Allokation zeigt, wie Ihr Portfolio aufgeteilt ist.",
                "**Verfolgen Sie Ihre Dividenden.** Die Seite Dividenden listet auf, was Sie erhalten haben und was noch kommt.",
            ),
            button="Portfyl öffnen",
            note="Sie erhalten diese E-Mail nur, weil Sie Tipps von Portfyl angefordert haben.",
            link="Diese E-Mails abbestellen",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Ihr Portfyl-Portfolio ist noch leer",
            preheader="Der Import dauert etwa eine Minute.",
            heading="Bereit, Ihr Portfolio zu sehen?",
            paragraphs=(
                "Sie haben sich vor ein paar Tagen registriert, aber Ihr Arbeitsbereich enthält noch keine "
                "Transaktionen. Der Import dauert etwa eine Minute: Laden Sie Ihre Historie bei Ihrem Broker "
                "herunter und laden Sie sie auf der Seite Import hoch. Vor dem Speichern sehen Sie eine Vorschau.",
                "Keine Datei zur Hand? Sie können sich zuerst mit Demodaten umsehen.",
            ),
            button="Meine Transaktionen importieren",
            note="Sie erhalten diese E-Mail nur, weil Sie Tipps von Portfyl angefordert haben.",
            link="Diese E-Mails abbestellen",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="Ihre Portfyl-Pro-Testphase endet am {date}",
            preheader="Wählen Sie einen Tarif, um die Pro-Funktionen zu behalten.",
            heading="Ihre Pro-Testphase endet bald",
            paragraphs=(
                "Ihre kostenlose Pro-Testphase endet am **{date}**. Danach wechselt Ihr Arbeitsbereich in "
                "den Tarif Free. Nichts wird gelöscht.",
                "Um die Pro-Funktionen zu behalten, wählen Sie bis dahin einen Tarif. Die Testphase "
                "erfordert keine Karte, Ihnen wird also nichts berechnet, wenn Sie nichts tun.",
            ),
            button="Tarife ansehen",
            note="Sie erhalten diese E-Mail nur, weil Sie Erinnerungen von Portfyl angefordert haben.",
            link="Diese E-Mails abbestellen",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Sie erhalten diese E-Mail, weil sie Ihr Portfyl-Konto betrifft.",
        "address": "Sie erhalten diese E-Mail, weil jemand diese Adresse bei Portfyl eingegeben hat.",
        "lifecycle": "Sie haben Tipps und Erinnerungen von Portfyl angefordert (Jakub Zoubek, Brusinková 1983, "
        "252 28 Černošice, Tschechien). Sie können sie jederzeit über den Abmeldelink oben beenden.",
    },
    footer_help="Brauchen Sie Hilfe? support@portfyl.com",
    unknown_device="Unbekanntes Gerät",
    unknown_country="Unbekannt",
    refund_full_amount="Der gesamte gezahlte Betrag",
    phone_label="Tel.",
    decimal_separator=",",
    months=(
        "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember",
    ),
    date_pattern="{day}. {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
