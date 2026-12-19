"""Dutch e-mail copy (informal "je" as in the app dictionary, "e-mail")."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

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
                "We hebben je herroeping van het abonnementscontract **{plan}** voor **{email}** ontvangen. Het abonnement is stopgezet en we hebben de betalingsaanbieder gevraagd het hieronder vermelde bedrag terug te betalen: het volledige bedrag dat je hebt betaald. We houden niets in.",
                "Het geld gaat terug naar je oorspronkelijke betaalmethode, meestal binnen 5 tot 10 werkdagen. De betalingsaanbieder stuurt een eigen bewijs. Je werkruimte blijft bestaan in het Free-abonnement, tenzij je die als onderdeel van de herroeping hebt verwijderd.",
            ),
            facts=(("Overeenkomst", "Portfyl {plan}"), ("Besteld op", "{order_date}"), ("Herroeping ontvangen", "{datetime}"), ("Terugbetaling", "{amount}")),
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
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: bevestiging van je overeenkomst",
            preheader="Prijs, verlenging, herroepingsknop en voorwaarden op één plek.",
            heading="Je overeenkomst is bevestigd",
            paragraphs=(
                "Bedankt voor je abonnement op Portfyl **{plan}**. Deze e-mail bevestigt de "
                "overeenkomst voor **{email}**. We sturen hem voordat je betaalde functies worden "
                "ingeschakeld.",
                "Bewaar hem goed: hij bevat wat we volgens de wet schriftelijk moeten bevestigen. "
                "De verkoper is Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Tsjechië "
                "(support@portfyl.com{phone}). Het betalingsbewijs krijg je apart van onze betaalpartner "
                "Link (Stripe), die de betaling int.",
                "De gebruiksvoorwaarden in de versie die gold bij je bestelling zitten als pdf in het Engels in de bijlage van deze e-mail.",
            ),
            facts=(
                ("Overeenkomst", "Portfyl {plan}"),
                ("Prijs per maand, incl. btw", "{price}"),
                ("Besteld op", "{datetime}"),
                ("Verlenging", "Elke maand, tot je opzegt"),
                ("Minimale looptijd", "Geen"),
                ("Gebruiksvoorwaarden", "Versie {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Verlenging en opzegging",
                    paragraphs=(
                        "Het abonnement wordt elke maand automatisch verlengd tegen dezelfde prijs, "
                        "tot je het opzegt. Er is geen minimale looptijd. Je kunt op elk moment "
                        "opzeggen op de pagina Abonnementen met de knop ‘Abonnement opzeggen’; de "
                        "opzegging gaat in aan het einde van de maand die je al hebt betaald.",
                    ),
                ),
                EmailSection(
                    heading="Je herroepingsrecht",
                    paragraphs=(
                        "Als consument kun je binnen 14 dagen na de bestelling zonder opgave van "
                        "redenen van de overeenkomst afzien. Het makkelijkst: open de pagina "
                        "Abonnementen en klik bovenaan in het overzicht ‘Je abonnement’ op de knop "
                        "**‘Hier van de overeenkomst afzien’**. De knop blijft er tijdens de hele "
                        "herroepingstermijn staan, ook als je het abonnement ondertussen opzegt. Je "
                        "kunt de overeenkomst ook herroepen met een ondubbelzinnige verklaring aan "
                        "support@portfyl.com, bijvoorbeeld met het modelformulier hieronder.",
                        "Je hebt gevraagd om het abonnement direct te laten ingaan. Als je binnen de 14 dagen "
                        "herroept, betalen wij het volledige bedrag dat je hebt betaald terug, zonder iets in "
                        "te houden, zonder onnodige vertraging op je oorspronkelijke betaalmethode, uiterlijk "
                        "binnen 14 dagen na ontvangst van je herroeping.",
                        "Je kunt je herroepingsrecht ook online uitoefenen via {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="Je verzoek om direct te starten",
                    paragraphs=(
                        "Voordat je betaalde, heb je uitdrukkelijk gevraagd om het abonnement direct te laten "
                        "ingaan. Als je binnen de 14 dagen herroept, betalen wij het volledige bedrag dat je "
                        "hebt betaald terug. We hebben dit verzoek vastgelegd op **{consent_datetime}** "
                        "(tekstversie {consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Modelformulier voor herroeping",
                    paragraphs=(
                        "Vul dit formulier alleen in en stuur het alleen terug als je de overeenkomst "
                        "wilt herroepen. Het gebruik van het formulier is niet verplicht.",
                    ),
                    lines=(
                        "Aan: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Tsjechië, "
                        "e-mail support@portfyl.com",
                        "Ik deel u hierbij mede dat ik mijn overeenkomst betreffende de levering van de "
                        "volgende dienst herroep: betaald abonnement op de dienst Portfyl "
                        "(abonnement: {plan})",
                        "Besteld op: {order_date}",
                        "Naam van de consument: ……………",
                        "Adres van de consument: ……………",
                        "E-mailadres van het Portfyl-account (optioneel): {email}",
                        "Datum: ……………",
                        "Handtekening van de consument (alleen wanneer dit formulier op papier wordt "
                        "ingediend): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Pagina Abonnementen openen",
            note="Op deze overeenkomst zijn de gebruiksvoorwaarden van toepassing in de versie die gold "
            "bij je bestelling (versie {terms_version}). Vragen? Schrijf naar support@portfyl.com.",
            link="Gebruiksvoorwaarden lezen",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Je Portfyl-abonnement is overgegaan naar Free",
            preheader="De betaling is mislukt. Je gegevens blijven bewaard.",
            heading="Betaling mislukt: je account is overgegaan naar Free",
            paragraphs=(
                "De betaling voor je Portfyl-abonnement **{plan}** is niet gelukt, ook niet na de nieuwe pogingen van de betalingsaanbieder. De respijtperiode eindigde op **{date}**, dus de werkruimte van **{email}** draait nu op het abonnement Free.",
                "Je gegevens blijven bewaard: portefeuilles, transacties en imports worden niet verwijderd. Alleen de functies van het betaalde abonnement zijn uitgeschakeld.",
                "Wil je je abonnement terug? Kies het opnieuw op de pagina Abonnementen en betaal met een werkende betaalmethode.",
            ),
            button="Abonnement herstellen",
            note="Vragen? Schrijf naar support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Je Portfyl-account is beperkt",
            preheader="Waarom we dit hebben gedaan en hoe je bezwaar kunt maken.",
            heading="Je account is beperkt",
            paragraphs=(
                "Op **{date}** hebben we het Portfyl-account **{email}** geblokkeerd. Je kunt niet "
                "meer inloggen en je actieve sessies zijn beëindigd. Je gegevens hebben we hierdoor "
                "niet verwijderd.",
                "**Feiten en redenen:** {reason}",
                "**Rechtsgrond:** art. 15.2 van de gebruiksvoorwaarden, eventueel samen met art. 10 "
                "als je de gebruiksregels hebt overtreden, of een veiligheids- of wettelijke "
                "noodzaak. Een persoon heeft dit besluit genomen; het is niet geautomatiseerd "
                "genomen.",
            ),
            bullets=(
                "**Bezwaar maken:** schrijf naar support@portfyl.com en leg uit waarom je het besluit "
                "onjuist vindt. We beoordelen elk bezwaar en antwoorden zonder onnodige vertraging.",
                "**Andere mogelijkheden:** je kunt je ook wenden tot een instantie voor buitengerechtelijke "
                "geschillenbeslechting of tot de rechter. Deze wegen blijven voor je open, wat wij ook "
                "besluiten.",
                "**Je gegevens:** je kunt ons vragen om een export van je gegevens "
                "(art. 8.6 van de voorwaarden).",
            ),
            note="Vragen hierover? Schrijf naar support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Drie tips om met Portfyl te beginnen",
            preheader="Import, allocatie en dividenden in een paar minuten.",
            heading="Welkom bij Portfyl",
            paragraphs=("Bedankt voor je aanmelding. Drie kleine tips om het meeste uit Portfyl te halen:",),
            bullets=(
                "**Importeer je geschiedenis.** Upload op de pagina Importeren een export van je broker. "
                "Je ziet een voorbeeld voordat er iets wordt opgeslagen.",
                "**Controleer je allocatie.** De pagina Allocatie laat zien hoe je portfolio is verdeeld.",
                "**Volg je dividenden.** De pagina Dividenden toont wat je hebt ontvangen en wat er nog aankomt.",
            ),
            button="Portfyl openen",
            note="Je ontvangt deze e-mail alleen omdat je ervoor hebt gekozen tips van Portfyl te krijgen.",
            link="Afmelden voor deze e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Je Portfyl-portfolio is nog leeg",
            preheader="Importeren duurt ongeveer een minuut.",
            heading="Klaar om je portfolio te zien?",
            paragraphs=(
                "Je hebt je een paar dagen geleden aangemeld, maar je werkruimte bevat nog geen "
                "transacties. Importeren duurt ongeveer een minuut: download je geschiedenis bij je broker "
                "en upload die op de pagina Importeren. Je ziet een voorbeeld voordat er iets wordt opgeslagen.",
                "Geen bestand bij de hand? Je kunt eerst rondkijken met demodata.",
            ),
            button="Mijn transacties importeren",
            note="Je ontvangt deze e-mail alleen omdat je ervoor hebt gekozen tips van Portfyl te krijgen.",
            link="Afmelden voor deze e-mails",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="Je Portfyl Pro-proefperiode eindigt op {date}",
            preheader="Kies een abonnement om de Pro-functies te behouden.",
            heading="Je Pro-proefperiode eindigt binnenkort",
            paragraphs=(
                "Je gratis Pro-proefperiode eindigt op **{date}**. Daarna gaat je werkruimte over naar "
                "het Free-abonnement. Er wordt niets verwijderd.",
                "Kies vóór die datum een abonnement als je de Pro-functies wilt behouden. De proefperiode "
                "vraagt geen kaart, dus als je niets doet, wordt er niets van je afgeschreven.",
            ),
            button="Abonnementen bekijken",
            note="Je ontvangt deze e-mail alleen omdat je ervoor hebt gekozen herinneringen van Portfyl te krijgen.",
            link="Afmelden voor deze e-mails",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Je ontvangt deze e-mail omdat deze over je Portfyl-account gaat.",
        "address": "Je ontvangt deze e-mail omdat iemand dit adres heeft ingevoerd bij Portfyl.",
        "lifecycle": "Je hebt ervoor gekozen tips en herinneringen van Portfyl te ontvangen (Jakub Zoubek, Brusinková 1983, "
        "252 28 Černošice, Tsjechië). Je kunt ze op elk moment stoppen met de afmeldlink hierboven.",
    },
    footer_help="Hulp nodig? support@portfyl.com",
    unknown_device="Onbekend apparaat",
    unknown_country="Onbekend",
    refund_full_amount="Het volledige bedrag dat je hebt betaald",
    phone_label="tel.",
    decimal_separator=",",
    months=(
        "januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december",
    ),
    date_pattern="{day} {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
