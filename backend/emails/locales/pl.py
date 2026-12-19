"""Polish e-mail copy (informal "ty" as in the app dictionary, "e-mail")."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Potwierdź swój e-mail w Portfylu",
            preheader="Jedno kliknięcie i Twoje konto jest gotowe.",
            heading="Potwierdź swój e-mail",
            paragraphs=(
                "Witaj w Portfylu! Potwierdź adres **{email}**, "
                "aby dokończyć zakładanie konta.",
            ),
            button="Potwierdź e-mail",
            note="Jeśli konto w Portfylu nie zostało założone przez Ciebie, "
            "możesz zignorować ten e-mail.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Zresetuj hasło do konta Portfyl",
            preheader="Wybierz nowe hasło. Link działa przez 1 godzinę.",
            heading="Zresetuj hasło",
            paragraphs=(
                "Otrzymaliśmy prośbę o zresetowanie hasła do konta **{email}**. "
                "Wybierz nowe za pomocą przycisku poniżej. "
                "Link działa przez 1 godzinę.",
            ),
            button="Wybierz nowe hasło",
            note="Jeśli to nie była Twoja prośba, możesz zignorować ten e-mail. "
            "Twoje hasło pozostaje bez zmian.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="Hasło do konta Portfyl zostało zmienione",
            preheader="Jeśli to Ty, nie musisz nic więcej robić.",
            heading="Hasło zostało zmienione",
            paragraphs=(
                "Hasło do konta **{email}** zostało właśnie zmienione. Jeśli to Ty, nie musisz nic więcej robić.",
            ),
            facts=(("Kiedy", "{datetime}"),),
            button="To nie ja",
            note="Przyciskiem od razu zresetujesz hasło. Jeśli to nie zadziała, napisz do nas na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Twoje konto Portfyl zostanie usunięte {date}",
            preheader="Do tego czasu możesz zmienić zdanie.",
            heading="Usunięcie konta jest zaplanowane",
            paragraphs=(
                "Dostaliśmy prośbę o usunięcie Twojego konta Portfyl wraz ze wszystkimi danymi. Do podanej niżej daty możesz zmienić zdanie.",
            ),
            facts=(("Konto", "{email}"), ("Usuniemy je", "{date}")),
            button="Zachowaj moje konto",
            note="Jeśli to nie Twoja prośba, anuluj usunięcie przyciskiem i zmień hasło.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Twoje konto Portfyl zostało usunięte",
            preheader="Ostatni e-mail dotyczący tego konta.",
            heading="Konto zostało usunięte",
            paragraphs=(
                "Usunęliśmy konto **{email}** i jego dane, zgodnie z Twoją prośbą. To ostatni e-mail, który w tej sprawie wysyłamy.",
                "W każdej chwili możesz wrócić i założyć nowe konto.",
            ),
            note="Masz pytania? Napisz do nas na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Nowe logowanie na Twoje konto Portfyl",
            preheader="Jeśli to Ty, nie musisz nic więcej robić.",
            heading="Nowe logowanie na Twoje konto",
            paragraphs=("Zauważyliśmy nowe logowanie na Twoje konto Portfyl.",),
            facts=(
                ("Urządzenie", "{device}"),
                ("Kraj", "{country}"),
                ("Kiedy", "{datetime}"),
            ),
            button="Sprawdź swoje urządzenia",
            note="To nie Ty? Od razu zresetuj hasło i wyloguj pozostałe urządzenia.",
            link="Zresetuj moje hasło",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="Otrzymaliśmy Twoje odstąpienie od umowy z Portfylem",
            preheader="Subskrypcja jest anulowana, a płatność jest zwracana.",
            heading="Odstąpienie potwierdzone",
            paragraphs=(
                "Otrzymaliśmy Twoje odstąpienie od umowy subskrypcji **{plan}** dla **{email}**. Subskrypcja jest anulowana, a operatora płatności poprosiliśmy o zwrot kwoty wskazanej poniżej, czyli pełnej kwoty, którą zapłaciłeś(-aś). Niczego nie zatrzymujemy.",
                "Pieniądze wracają na pierwotną metodę płatności, zwykle w ciągu 5-10 dni roboczych. Operator płatności wysyła własne potwierdzenie. Twoja przestrzeń robocza pozostaje w planie Free, chyba że usunąłeś(-aś) ją w ramach odstąpienia.",
            ),
            facts=(("Umowa", "Portfyl {plan}"), ("Zamówiono", "{order_date}"), ("Odstąpienie otrzymane", "{datetime}"), ("Zwrot pieniędzy", "{amount}")),
            note="Pytania? Napisz na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="Płatność za Portfyl nie powiodła się",
            preheader="Zaktualizuj metodę płatności, aby zachować plan {plan}.",
            heading="Nie udało się pobrać płatności",
            paragraphs=(
                "Ostatnia płatność za Twój plan **{plan}** w Portfylu nie przeszła. Plan pozostaje aktywny do **{date}**, a operator płatności ponawia próbę.",
                "Aby zachować plan, zaktualizuj metodę płatności przed tą datą. Potem przestrzeń robocza przejdzie na plan Free. Nic nie jest usuwane.",
            ),
            button="Zaktualizuj metodę płatności",
            note="Już naprawione? Wtedy możesz zignorować ten e-mail.",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: potwierdzenie umowy",
            preheader="Cena, odnawianie, przycisk odstąpienia i regulamin w jednym miejscu.",
            heading="Umowa została potwierdzona",
            paragraphs=(
                "Dziękujemy za subskrypcję Portfyl **{plan}**. Ten e-mail potwierdza umowę "
                "dla **{email}**. Wysyłamy go, zanim włączą się Twoje płatne funkcje.",
                "Zachowaj go: zawiera to, co prawo zobowiązuje nas potwierdzić na piśmie. Sprzedawcą jest "
                "Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Czechy "
                "(support@portfyl.com{phone}). Potwierdzenie płatności wyśle Ci osobno nasz partner "
                "płatniczy Link (Stripe), który przyjmuje płatność.",
                "Regulamin w wersji obowiązującej w chwili Twojego zamówienia jest dołączony do tego e-maila w formacie PDF, w języku angielskim.",
            ),
            facts=(
                ("Umowa", "Portfyl {plan}"),
                ("Cena miesięcznie, z VAT", "{price}"),
                ("Zamówiono", "{datetime}"),
                ("Odnawianie", "Co miesiąc, dopóki nie anulujesz"),
                ("Minimalny okres", "Brak"),
                ("Regulamin", "Wersja {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Odnawianie i anulowanie",
                    paragraphs=(
                        "Subskrypcja odnawia się automatycznie co miesiąc za tę samą cenę, dopóki jej "
                        "nie anulujesz. Nie ma minimalnego okresu zobowiązania. Możesz ją anulować w "
                        "dowolnym momencie na stronie Plany przyciskiem „Anuluj subskrypcję”; anulowanie "
                        "obowiązuje od końca miesiąca, który już opłaciłeś(-aś).",
                    ),
                ),
                EmailSection(
                    heading="Twoje prawo do odstąpienia od umowy",
                    paragraphs=(
                        "Jako konsument możesz odstąpić od tej umowy w ciągu 14 dni od zamówienia, "
                        "bez podawania przyczyny. Najprościej: otwórz stronę Plany i naciśnij u góry, w "
                        "podsumowaniu „Twoja subskrypcja”, przycisk **„Odstąp tutaj od umowy”**. "
                        "Pozostaje tam przez cały okres na odstąpienie, nawet jeśli w międzyczasie "
                        "anulujesz subskrypcję. Możesz też odstąpić od umowy w drodze każdego "
                        "jednoznacznego oświadczenia wysłanego na support@portfyl.com, na przykład "
                        "za pomocą poniższego wzoru formularza.",
                        "Poprosiłeś(-aś), aby subskrypcja rozpoczęła się natychmiast. Jeśli odstąpisz od umowy "
                        "w ciągu 14 dni, zwrócimy Ci całą zapłaconą kwotę, niczego nie zatrzymując, bez zbędnej "
                        "zwłoki, najpóźniej w ciągu 14 dni od otrzymania odstąpienia, na pierwotną metodę "
                        "płatności.",
                        "Możesz również skorzystać z prawa do odstąpienia od umowy online pod adresem {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="Twoja prośba o natychmiastowe rozpoczęcie",
                    paragraphs=(
                        "Przed zapłatą wyraźnie poprosiłeś(-aś), aby subskrypcja rozpoczęła się natychmiast. "
                        "Jeśli odstąpisz od umowy w ciągu 14 dni, zwrócimy Ci całą zapłaconą kwotę. Tę prośbę "
                        "zapisaliśmy **{consent_datetime}** (wersja treści {consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Wzór formularza odstąpienia od umowy",
                    paragraphs=(
                        "Formularz ten wypełnij i odeślij tylko wtedy, gdy chcesz odstąpić od umowy. "
                        "Skorzystanie z formularza nie jest obowiązkowe.",
                    ),
                    lines=(
                        "Adresat: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Czechy, "
                        "e-mail support@portfyl.com",
                        "Ja niniejszym informuję o moim odstąpieniu od umowy o "
                        "świadczenie następującej usługi: płatna subskrypcja usługi Portfyl "
                        "(plan: {plan})",
                        "Data zamówienia: {order_date}",
                        "Imię i nazwisko konsumenta: ……………",
                        "Adres konsumenta: ……………",
                        "E-mail konta Portfyl (opcjonalnie): {email}",
                        "Data: ……………",
                        "Podpis konsumenta (tylko jeżeli formularz jest przesyłany w wersji papierowej): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Otwórz stronę Plany",
            note="Do tej umowy stosuje się regulamin w wersji obowiązującej w chwili Twojego zamówienia "
            "(wersja {terms_version}). Pytania? Napisz na support@portfyl.com.",
            link="Przeczytaj regulamin",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Twój plan w Portfyl przeszedł na Free",
            preheader="Płatność nie powiodła się. Twoje dane zostają.",
            heading="Płatność nie powiodła się, konto przeszło na Free",
            paragraphs=(
                "Płatność za Twój plan **{plan}** w Portfylu nie przeszła, także po ponownych próbach operatora płatności. Okres karencji zakończył się **{date}**, dlatego przestrzeń robocza **{email}** działa teraz w planie Free.",
                "Twoje dane zostają: portfele, transakcje i importy nie są usuwane. Wyłączone są tylko funkcje płatnego planu.",
                "Aby odzyskać plan, wybierz go ponownie na stronie Plany i zapłać działającą metodą płatności.",
            ),
            button="Przywróć plan",
            note="Pytania? Napisz na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Twoje konto Portfyl zostało ograniczone",
            preheader="Dlaczego tak zrobiliśmy i jak możesz się odwołać.",
            heading="Twoje konto zostało ograniczone",
            paragraphs=(
                "Dnia **{date}** zablokowaliśmy konto Portfyl **{email}**. Nie możesz się już na "
                "nie zalogować, a Twoje aktywne sesje zostały zakończone. Z tego powodu nie usunęliśmy Twoich danych.",
                "**Okoliczności i powody:** {reason}",
                "**Podstawa prawna:** pkt 15.2 regulaminu, w stosownych przypadkach łącznie z pkt 10, "
                "jeżeli naruszyłeś(-aś) zasady korzystania, albo potrzeba bezpieczeństwa lub wymóg "
                "prawny. Decyzję podjął człowiek; nie została podjęta w sposób zautomatyzowany.",
            ),
            bullets=(
                "**Jak się odwołać:** napisz na support@portfyl.com i wyjaśnij, dlaczego uważasz, że "
                "decyzja jest błędna. Rozpatrujemy każde zastrzeżenie i odpowiadamy bez zbędnej zwłoki.",
                "**Inne możliwości:** możesz też zwrócić się do organu pozasądowego rozstrzygania "
                "sporów lub do sądu. Te drogi pozostają dla Ciebie otwarte, niezależnie od naszej decyzji.",
                "**Twoje dane:** możesz poprosić nas o eksport swoich danych (pkt 8.6 regulaminu).",
            ),
            note="Pytania? Napisz na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Trzy wskazówki na start z Portfylem",
            preheader="Import, alokacja i dywidendy w kilka minut.",
            heading="Witaj w Portfylu",
            paragraphs=("Dziękujemy za rejestrację. Trzy drobne wskazówki, jak najlepiej wykorzystać Portfyl:",),
            bullets=(
                "**Zaimportuj historię.** Na stronie Import wgraj eksport od swojego brokera. "
                "Przed zapisaniem zobaczysz podgląd.",
                "**Sprawdź alokację.** Strona Alokacja pokazuje, jak podzielone jest Twoje portfolio.",
                "**Śledź dywidendy.** Strona Dywidendy wyświetla to, co otrzymałeś(-aś), i to, co jeszcze przed Tobą.",
            ),
            button="Otwórz Portfyl",
            note="Dostajesz ten e-mail tylko dlatego, że zdecydowałeś(-aś) się otrzymywać wskazówki od Portfyla.",
            link="Wypisz się z tych e-maili",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Twoje portfolio w Portfylu jest wciąż puste",
            preheader="Import zajmuje około minuty.",
            heading="Chcesz zobaczyć swoje portfolio?",
            paragraphs=(
                "Zarejestrowałeś(-aś) się kilka dni temu, ale Twoja przestrzeń robocza nie ma jeszcze "
                "żadnych transakcji. Import zajmuje około minuty: pobierz historię od brokera i wgraj ją "
                "na stronie Import. Przed zapisaniem zobaczysz podgląd.",
                "Nie masz pliku pod ręką? Najpierw możesz się rozejrzeć na danych demonstracyjnych.",
            ),
            button="Zaimportuj transakcje",
            note="Dostajesz ten e-mail tylko dlatego, że zdecydowałeś(-aś) się otrzymywać wskazówki od Portfyla.",
            link="Wypisz się z tych e-maili",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="Okres próbny Portfyl Pro kończy się {date}",
            preheader="Wybierz plan, aby zachować funkcje Pro.",
            heading="Twój okres próbny Pro wkrótce się kończy",
            paragraphs=(
                "Twój bezpłatny okres próbny Pro kończy się **{date}**. Potem Twoja przestrzeń robocza "
                "przejdzie na plan Free. Nic nie jest usuwane.",
                "Aby zachować funkcje Pro, wybierz plan przed tą datą. Okres próbny nie wymaga karty, "
                "więc jeśli nic nie zrobisz, nic nie zostanie pobrane.",
            ),
            button="Zobacz plany",
            note="Dostajesz ten e-mail tylko dlatego, że zdecydowałeś(-aś) się otrzymywać przypomnienia od Portfyla.",
            link="Wypisz się z tych e-maili",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Dostajesz ten e-mail, ponieważ dotyczy Twojego konta Portfyl.",
        "address": "Dostajesz ten e-mail, ponieważ ktoś wpisał ten adres w Portfylu.",
        "lifecycle": "Zdecydowałeś(-aś) się otrzymywać wskazówki i przypomnienia od Portfyla (Jakub Zoubek, Brusinková 1983, "
        "252 28 Černošice, Czechy). Możesz z nich zrezygnować w każdej chwili, korzystając z linku do wypisania się powyżej.",
    },
    footer_help="Potrzebujesz pomocy? support@portfyl.com",
    unknown_device="Nieznane urządzenie",
    unknown_country="Nieznany",
    refund_full_amount="Cała zapłacona kwota",
    phone_label="tel.",
    decimal_separator=",",
    months=(
        "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia",
    ),
    date_pattern="{day} {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
