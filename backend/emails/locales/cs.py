"""Czech e-mail copy (the reviewed text from the design spec, formal address)."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Potvrďte svůj e-mail pro Portfyl",
            preheader="Stačí jedno kliknutí a účet je připravený.",
            heading="Potvrďte svůj e-mail",
            paragraphs=(
                "Vítejte v Portfylu! Potvrďte adresu **{email}** a dokončete tím založení účtu.",
            ),
            button="Potvrdit e-mail",
            note="Pokud jste si účet v Portfylu nezakládali, tento e-mail můžete ignorovat.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Obnovení hesla k Portfylu",
            preheader="Nastavte si nové heslo. Odkaz platí 1 hodinu.",
            heading="Obnovte si heslo",
            paragraphs=(
                "Dostali jsme žádost o obnovení hesla k účtu **{email}**. "
                "Nové heslo si nastavíte tlačítkem níže. Odkaz platí 1 hodinu.",
            ),
            button="Nastavit nové heslo",
            note="Pokud jste o obnovení nežádali, tento e-mail můžete ignorovat. "
            "Vaše heslo zůstává stejné.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="Heslo k účtu Portfyl bylo změněno",
            preheader="Pokud jste to byli vy, nemusíte nic dělat.",
            heading="Heslo bylo změněno",
            paragraphs=(
                "Heslo k účtu **{email}** bylo právě změněno. Pokud jste to byli vy, nemusíte nic dělat.",
            ),
            facts=(("Kdy", "{datetime}"),),
            button="To jsem nebyl/a já",
            note="Tlačítkem si heslo hned obnovíte. Kdyby to nešlo, napište nám na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Váš účet Portfyl bude smazán {date}",
            preheader="Do té doby si to můžete rozmyslet.",
            heading="Smazání účtu je naplánováno",
            paragraphs=(
                "Požádali jste o smazání účtu Portfyl včetně všech dat. Do uvedeného data si to můžete rozmyslet.",
            ),
            facts=(("Účet", "{email}"), ("Smažeme ho", "{date}")),
            button="Ponechat účet",
            note="Pokud jste o smazání nežádali, zrušte ho tlačítkem a změňte si heslo.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Váš účet Portfyl byl smazán",
            preheader="Poslední e-mail k tomuto účtu.",
            heading="Účet je smazaný",
            paragraphs=(
                "Účet **{email}** i jeho data jsme na vaši žádost smazali. Je to poslední e-mail, který vám k němu posíláme.",
                "Kdykoli se můžete vrátit a založit si nový.",
            ),
            note="Máte k tomu otázku? Napište nám na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Nové přihlášení k účtu Portfyl",
            preheader="Pokud jste to byli vy, nemusíte nic dělat.",
            heading="Nové přihlášení k vašemu účtu",
            paragraphs=("Zaznamenali jsme nové přihlášení k vašemu účtu Portfyl.",),
            facts=(
                ("Zařízení", "{device}"),
                ("Země", "{country}"),
                ("Kdy", "{datetime}"),
            ),
            button="Zkontrolovat zařízení",
            note="Nebyli jste to vy? Ihned si změňte heslo a odhlaste ostatní zařízení.",
            link="Obnovit heslo",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="Přijali jsme vaše odstoupení od smlouvy s Portfylem",
            preheader="Předplatné je zrušeno a platba se vrací.",
            heading="Odstoupení potvrzeno",
            paragraphs=(
                "Přijali jsme vaše odstoupení od smlouvy o předplatném **{plan}** pro **{email}**. Předplatné je zrušeno a poskytovatele plateb jsme požádali o vrácení částky uvedené níže, tedy celé částky, kterou jste zaplatili. Nic si nezadržujeme.",
                "Peníze se vrátí na původní platební metodu, obvykle do 5 až 10 pracovních dnů. Poskytovatel plateb pošle vlastní doklad. Pracovní prostor zůstává na tarifu Free, pokud jste ho v rámci odstoupení nesmazali.",
            ),
            facts=(("Smlouva", "Portfyl {plan}"), ("Objednáno", "{order_date}"), ("Odstoupení přijato", "{datetime}"), ("Vrácení peněz", "{amount}")),
            note="Dotazy? Napište na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="Platba za Portfyl se nezdařila",
            preheader="Aktualizujte platební metodu, ať si tarif {plan} ponecháte.",
            heading="Platbu se nepodařilo strhnout",
            paragraphs=(
                "Poslední platba za tarif **{plan}** v Portfylu neproběhla. Tarif zůstává aktivní do **{date}**, než poskytovatel plateb zkusí platbu znovu.",
                "Chcete-li si tarif ponechat, do té doby aktualizujte platební metodu. Poté pracovní prostor přejde na tarif Free. Nic se nemaže.",
            ),
            button="Aktualizovat platební metodu",
            note="Už jste to opravili? Pak tento e-mail můžete ignorovat.",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: potvrzení smlouvy",
            preheader="Cena, obnovování, tlačítko pro odstoupení a podmínky na jednom místě.",
            heading="Smlouva je potvrzena",
            paragraphs=(
                "Děkujeme, že jste si předplatili Portfyl **{plan}**. Tento e-mail potvrzuje smlouvu "
                "pro **{email}**. Posíláme ho dřív, než se vám zapnou placené funkce.",
                "Uschovejte si ho: obsahuje to, co nám zákon ukládá potvrdit písemně. Prodávajícím je "
                "Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Česká republika "
                "(support@portfyl.com{phone}). Doklad o platbě vám zvlášť pošle náš platební partner Link "
                "(Stripe), který platbu přijímá.",
                "Obchodní podmínky ve znění platném při vaší objednávce jsou v příloze tohoto e-mailu (PDF).",
            ),
            facts=(
                ("Smlouva", "Portfyl {plan}"),
                ("Cena za měsíc včetně DPH", "{price}"),
                ("Objednáno", "{datetime}"),
                ("Obnovování", "Každý měsíc, dokud nezrušíte"),
                ("Minimální doba", "Žádná"),
                ("Podmínky užívání", "Verze {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Obnovování a zrušení",
                    paragraphs=(
                        "Předplatné se automaticky obnovuje každý měsíc za stejnou cenu, dokud ho "
                        "nezrušíte. Minimální doba závazku není. Zrušit ho můžete kdykoli na stránce "
                        "Tarify tlačítkem „Zrušit předplatné“; zrušení platí ke konci měsíce, který "
                        "už máte zaplacený.",
                    ),
                ),
                EmailSection(
                    heading="Vaše právo odstoupit od smlouvy",
                    paragraphs=(
                        "Jako spotřebitel můžete od smlouvy do 14 dnů od objednávky odstoupit bez "
                        "udání důvodu. Nejjednodušeji: na stránce Tarify stiskněte nahoře v přehledu "
                        "„Vaše předplatné“ tlačítko **„Zde odstoupit od smlouvy“**. Zůstává tam po "
                        "celou lhůtu, i když předplatné mezitím zrušíte. Odstoupit můžete také "
                        "jakýmkoli jednoznačným prohlášením zaslaným na support@portfyl.com, "
                        "například vzorovým formulářem níže.",
                        "Požádali jste, aby předplatné začalo ihned. Odstoupíte-li do 14 dnů, vrátíme vám celou "
                        "zaplacenou částku, nic si nezadržíme, a to bez zbytečného odkladu, nejpozději do 14 "
                        "dnů od obdržení odstoupení, na původní platební metodu.",
                        "Můžete rovněž uplatnit své právo odstoupit od smlouvy online na {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="Vaše žádost o okamžité zahájení",
                    paragraphs=(
                        "Před zaplacením jste nás výslovně požádali, aby předplatné začalo ihned. Odstoupíte-li "
                        "do 14 dnů, vrátíme vám celou zaplacenou částku. Tuto žádost jsme zaznamenali "
                        "**{consent_datetime}** (verze znění {consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Vzorový formulář pro odstoupení od smlouvy",
                    paragraphs=(
                        "Tento formulář vyplňte a pošlete zpět, pouze pokud chcete od smlouvy "
                        "odstoupit. Použití formuláře není povinné.",
                    ),
                    lines=(
                        "Adresát: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Česká republika, "
                        "e-mail support@portfyl.com",
                        "Oznamuji, že tímto odstupuji od smlouvy o poskytnutí těchto služeb: placené "
                        "předplatné služby Portfyl (tarif: {plan})",
                        "Datum objednání: {order_date}",
                        "Jméno a příjmení spotřebitele: ……………",
                        "Adresa spotřebitele: ……………",
                        "E-mail účtu v Portfyl (nepovinné): {email}",
                        "Datum: ……………",
                        "Podpis spotřebitele (pouze pokud je formulář zasílán na listině): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Otevřít stránku Tarify",
            note="Pro tuto smlouvu platí obchodní podmínky ve znění platném při vaší objednávce "
            "(verze {terms_version}). Dotazy? Napište na support@portfyl.com.",
            link="Přečíst obchodní podmínky",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Váš tarif v Portfylu přešel na Free",
            preheader="Platba se nepodařila. Vaše data zůstávají.",
            heading="Platba se nepodařila, účet přešel na Free",
            paragraphs=(
                "Platba za váš tarif **{plan}** v Portfylu neproběhla ani po opakovaných pokusech poskytovatele plateb. Odklad skončil **{date}**, proto pracovní prostor **{email}** nyní běží na tarifu Free.",
                "Vaše data zůstávají: portfolia, transakce ani importy se nemažou. Vypnuté jsou jen funkce placeného tarifu.",
                "Tarif obnovíte na stránce Tarify: vyberte ho znovu a zaplaťte funkční platební metodou.",
            ),
            button="Obnovit tarif",
            note="Dotazy? Napište na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Váš účet Portfyl byl omezen",
            preheader="Proč jsme to udělali a jak se můžete ohradit.",
            heading="Váš účet byl omezen",
            paragraphs=(
                "Dne **{date}** jsme zablokovali účet Portfyl **{email}**. Už se k němu nelze "
                "přihlásit a vaše aktivní relace jsme ukončili. Vaše data jsme kvůli tomu nesmazali.",
                "**Skutečnosti a důvody:** {reason}",
                "**Právní důvod:** čl. 15.2 obchodních podmínek, případně spolu s čl. 10, pokud "
                "jste porušili pravidla používání, nebo bezpečnostní či zákonná potřeba. "
                "Rozhodl člověk; nešlo o automatizované rozhodnutí.",
            ),
            bullets=(
                "**Jak se ohradit:** napište na support@portfyl.com a vysvětlete, proč je podle vás "
                "rozhodnutí chybné. Každou námitku posoudíme a bez zbytečného odkladu odpovíme.",
                "**Další možnosti:** můžete se obrátit také na orgán pro mimosoudní řešení sporů "
                "nebo na soud. Tyto cesty vám zůstávají otevřené, ať rozhodneme jakkoli.",
                "**Vaše data:** můžete nás požádat o export svých dat (čl. 8.6 podmínek).",
            ),
            note="Dotazy? Napište na support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Tři tipy, jak začít s Portfylem",
            preheader="Import, alokace a dividendy za pár minut.",
            heading="Vítejte v Portfylu",
            paragraphs=("Děkujeme za registraci. Tři drobné tipy, jak z Portfylu vytěžit co nejvíc:",),
            bullets=(
                "**Importujte historii.** Na stránce Import nahrajte export od svého brokera. "
                "Před uložením uvidíte náhled.",
                "**Zkontrolujte alokaci.** Stránka Alokace ukazuje, jak je vaše portfolio rozložené.",
                "**Sledujte dividendy.** Stránka Dividendy vypisuje, co jste dostali a co vás čeká.",
            ),
            button="Otevřít Portfyl",
            note="Tento e-mail dostáváte jen proto, že jste si tipy od Portfylu vyžádali.",
            link="Odhlásit odběr těchto e-mailů",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Vaše portfolio v Portfylu je zatím prázdné",
            preheader="Import zabere asi minutu.",
            heading="Chcete vidět své portfolio?",
            paragraphs=(
                "Před pár dny jste se zaregistrovali, ale váš pracovní prostor zatím neobsahuje žádné "
                "transakce. Import zabere asi minutu: stáhněte si historii od brokera a nahrajte ji "
                "na stránce Import. Před uložením uvidíte náhled.",
                "Nemáte soubor po ruce? Nejdřív se můžete rozhlédnout na ukázkových datech.",
            ),
            button="Importovat transakce",
            note="Tento e-mail dostáváte jen proto, že jste si tipy od Portfylu vyžádali.",
            link="Odhlásit odběr těchto e-mailů",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="Zkušební doba Portfyl Pro končí {date}",
            preheader="Vyberte si tarif, ať si funkce Pro ponecháte.",
            heading="Zkušební doba Pro brzy končí",
            paragraphs=(
                "Vaše bezplatná zkušební doba Pro končí **{date}**. Poté váš pracovní prostor přejde "
                "na tarif Free. Nic se nemaže.",
                "Chcete-li si funkce Pro ponechat, vyberte si do té doby tarif. Zkušební doba nevyžaduje "
                "kartu, takže pokud neuděláte nic, nic se vám nestrhne.",
            ),
            button="Zobrazit tarify",
            note="Tento e-mail dostáváte jen proto, že jste si upozornění od Portfylu vyžádali.",
            link="Odhlásit odběr těchto e-mailů",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Tento e-mail jste dostali, protože se týká vašeho účtu Portfyl.",
        "address": "Tento e-mail jste dostali, protože někdo zadal tuto adresu v Portfylu.",
        "lifecycle": "Tipy a upozornění od Portfylu (Jakub Zoubek, Brusinková 1983, 252 28 Černošice, "
        "Česká republika) jste si vyžádali. Kdykoli je můžete zastavit odkazem pro odhlášení výše.",
    },
    footer_help="Potřebujete pomoc? support@portfyl.com",
    unknown_device="Neznámé zařízení",
    unknown_country="Neznámá",
    refund_full_amount="Celá zaplacená částka",
    phone_label="tel.",
    decimal_separator=",",
    months=(
        "ledna", "února", "března", "dubna", "května", "června", "července", "srpna", "září", "října", "listopadu", "prosince",
    ),
    date_pattern="{day}. {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
