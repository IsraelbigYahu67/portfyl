"""Dutch e-mail copy (informal "je" as in the app dictionary, "e-mail")."""

from emails.catalog import EmailContent, EmailKind, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Bevestig je e-mail voor Portfyl",
            preheader="Eén klik en je account is klaar.",
            heading="Bevestig je e-mail",
            paragraphs=(
                "Welkom bij Portfyl! Bevestig **{email}** "
                "om het instellen van je account af te ronden.",
            ),
            button="E-mail bevestigen",
            note="Heb je geen Portfyl-account aangemaakt? "
            "Dan kun je deze e-mail negeren.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Stel je Portfyl-wachtwoord opnieuw in",
            preheader="Kies een nieuw wachtwoord. De link werkt 1 uur.",
            heading="Wachtwoord opnieuw instellen",
            paragraphs=(
                "We hebben een verzoek ontvangen om het wachtwoord van **{email}** "
                "opnieuw in te stellen. Kies een nieuw wachtwoord met de knop "
                "hieronder. De link werkt 1 uur.",
            ),
            button="Kies een nieuw wachtwoord",
            note="Heb je dit niet aangevraagd? Dan kun je deze e-mail negeren. "
            "Je wachtwoord blijft hetzelfde.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="Je Portfyl-wachtwoord is gewijzigd",
            preheader="Als jij dit was, hoef je niets meer te doen.",
            heading="Je wachtwoord is gewijzigd",
            paragraphs=(
                "Het wachtwoord van **{email}** is zojuist gewijzigd. Als jij dit was, hoef je niets meer te doen.",
            ),
            facts=(("Wanneer", "{datetime}"),),
            button="Dat was ik niet",
            note="Met de knop kun je je wachtwoord meteen opnieuw instellen. Lukt dat niet, schrijf dan naar support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Je Portfyl-account wordt op {date} verwijderd",
            preheader="Tot dan kun je nog van gedachten veranderen.",
            heading="Verwijdering van je account is gepland",
            paragraphs=(
                "Je hebt ons gevraagd je Portfyl-account en alle gegevens te verwijderen. Tot de datum hieronder kun je nog van gedachten veranderen.",
            ),
            facts=(("Account", "{email}"), ("Wij verwijderen het op", "{date}")),
            button="Mijn account behouden",
            note="Heb je dit niet aangevraagd? Annuleer het dan met de knop en wijzig je wachtwoord.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Je Portfyl-account is verwijderd",
            preheader="De laatste e-mail over dit account.",
            heading="Je account is verwijderd",
            paragraphs=(
                "We hebben het account **{email}** en de bijbehorende gegevens verwijderd, zoals je vroeg. Dit is de laatste e-mail die we hierover sturen.",
                "Je bent altijd welkom om terug te komen en een nieuw account aan te maken.",
            ),
            note="Vragen hierover? Schrijf naar support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Nieuwe aanmelding bij je Portfyl-account",
            preheader="Als jij dit was, hoef je niets meer te doen.",
            heading="Nieuwe aanmelding bij je account",
            paragraphs=("We hebben een nieuwe aanmelding bij je Portfyl-account gezien.",),
            facts=(
                ("Apparaat", "{device}"),
                ("Land", "{country}"),
                ("Wanneer", "{datetime}"),
            ),
            button="Bekijk je apparaten",
            note="Was jij dit niet? Stel meteen je wachtwoord opnieuw in en meld andere apparaten af.",
            link="Mijn wachtwoord opnieuw instellen",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="We hebben je herroeping van het Portfyl-contract ontvangen",
            preheader="Je abonnement is stopgezet en je betaling wordt terugbetaald.",
            heading="Herroeping bevestigd",
            paragraphs=(
                "We hebben je herroeping van het abonnementscontract **{plan}** voor **{email}** ontvangen. Het abonnement is stopgezet en we hebben de betalingsaanbieder gevraagd het hieronder vermelde bedrag terug te betalen: alles wat je hebt betaald, min een evenredig deel voor de tijd dat je het abonnement hebt gebruikt (artikel 6.3 van de voorwaarden).",
                "Het geld gaat terug naar je oorspronkelijke betaalmethode, meestal binnen 5 tot 10 werkdagen. De betalingsaanbieder stuurt een eigen bewijs. Je werkruimte blijft bestaan in het Free-abonnement, tenzij je die als onderdeel van de herroeping hebt verwijderd.",
            ),
            facts=(("Overeenkomst", "Portfyl {plan}"), ("Besteld op", "{order_date}"), ("Herroeping ontvangen", "{datetime}"), ("Terugbetaling", "{amount}"), ("Ingehouden voor de gebruikstijd", "{retained}")),
            note="Vragen hierover? Schrijf naar support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="Je betaling voor Portfyl is mislukt",
            preheader="Werk je betaalmethode bij om je {plan}-abonnement te behouden.",
            heading="We konden je betaalmethode niet belasten",
            paragraphs=(
                "De laatste betaling voor je Portfyl-abonnement **{plan}** is niet gelukt. Je abonnement blijft actief tot **{date}** terwijl de betalingsaanbieder het opnieuw probeert.",
                "Werk je betaalmethode vóór die datum bij om je abonnement te behouden. Daarna gaat de werkruimte over naar Free. Er wordt niets verwijderd.",
            ),
            button="Betaalmethode bijwerken",
            note="Al opgelost? Dan kun je deze e-mail negeren.",
            footer_reason="account",
        ),
    },
    footer_reasons={
        "account": "Je ontvangt deze e-mail omdat deze over je Portfyl-account gaat.",
        "address": "Je ontvangt deze e-mail omdat iemand dit adres heeft ingevoerd bij Portfyl.",
    },
    footer_help="Hulp nodig? support@portfyl.com",
    unknown_device="Onbekend apparaat",
    unknown_country="Onbekend",
    refund_full_amount="Het volledige bedrag dat je hebt betaald",
    decimal_separator=",",
    months=(
        "januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december",
    ),
    date_pattern="{day} {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
