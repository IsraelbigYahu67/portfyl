"""Italian e-mail copy (tu, "e-mail" as in the app dictionary)."""

from emails.catalog import EmailContent, EmailKind, EmailSection, Locale

LOCALE = Locale(
    messages={
        EmailKind.VERIFY_EMAIL: EmailContent(
            subject="Conferma la tua e-mail per Portfyl",
            preheader="Basta un clic e il tuo account è pronto.",
            heading="Conferma la tua e-mail",
            paragraphs=(
                "Ti diamo il benvenuto su Portfyl! Conferma **{email}** "
                "per completare la configurazione del tuo account.",
            ),
            button="Conferma e-mail",
            note="Se non hai creato un account Portfyl, puoi ignorare questa e-mail.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_RESET: EmailContent(
            subject="Reimposta la tua password di Portfyl",
            preheader="Scegli una nuova password. Il link è valido per 1 ora.",
            heading="Reimposta la password",
            paragraphs=(
                "Abbiamo ricevuto una richiesta di reimpostazione della password "
                "per **{email}**. Scegline una nuova con il pulsante qui sotto. "
                "Il link è valido per 1 ora.",
            ),
            button="Scegli una nuova password",
            note="Se non l'hai richiesto, puoi ignorare questa e-mail. "
            "La tua password resta invariata.",
            footer_reason="address",
        ),
        EmailKind.PASSWORD_CHANGED: EmailContent(
            subject="La tua password di Portfyl è stata modificata",
            preheader="Se l'hai fatto tu, non devi fare altro.",
            heading="La tua password è stata modificata",
            paragraphs=(
                "La password di **{email}** è stata appena modificata. Se l'hai fatto tu, non devi fare altro.",
            ),
            facts=(("Quando", "{datetime}"),),
            button="Non l'ho fatto io",
            note="Con il pulsante puoi reimpostare subito la password. Se non funziona, scrivi a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETION_SCHEDULED: EmailContent(
            subject="Il tuo account Portfyl verrà eliminato il {date}",
            preheader="Fino ad allora puoi cambiare idea.",
            heading="L'eliminazione dell'account è programmata",
            paragraphs=(
                "Ci hai chiesto di eliminare il tuo account Portfyl e tutti i suoi dati. Puoi cambiare idea fino alla data indicata qui sotto.",
            ),
            facts=(("Account", "{email}"), ("Lo eliminiamo il", "{date}")),
            button="Mantieni il mio account",
            note="Se non l'hai richiesto tu, annulla con il pulsante e cambia la tua password.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_DELETED: EmailContent(
            subject="Il tuo account Portfyl è stato eliminato",
            preheader="L'ultima e-mail su questo account.",
            heading="Il tuo account è stato eliminato",
            paragraphs=(
                "Abbiamo eliminato l'account **{email}** e i suoi dati, come hai chiesto. È l'ultima e-mail che ti inviamo a riguardo.",
                "Puoi tornare e crearne uno nuovo quando vuoi.",
            ),
            note="Domande? Scrivi a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.NEW_SIGN_IN: EmailContent(
            subject="Nuovo accesso al tuo account Portfyl",
            preheader="Se sei stato tu, non devi fare altro.",
            heading="Nuovo accesso al tuo account",
            paragraphs=("Abbiamo notato un nuovo accesso al tuo account Portfyl.",),
            facts=(
                ("Dispositivo", "{device}"),
                ("Paese", "{country}"),
                ("Quando", "{datetime}"),
            ),
            button="Controlla i tuoi dispositivi",
            note="Non sei stato tu? Reimposta subito la password e disconnetti gli altri dispositivi.",
            link="Reimposta la mia password",
            footer_reason="account",
        ),
        EmailKind.WITHDRAWAL_CONFIRMED: EmailContent(
            subject="Abbiamo ricevuto il tuo recesso dal contratto Portfyl",
            preheader="L'abbonamento è annullato e il pagamento viene rimborsato.",
            heading="Recesso confermato",
            paragraphs=(
                "Abbiamo ricevuto il tuo recesso dal contratto di abbonamento **{plan}** per **{email}**. L'abbonamento è annullato e abbiamo chiesto al fornitore di pagamenti di rimborsarti l'importo indicato sotto, cioè l'intero importo che hai pagato. Non tratteniamo nulla.",
                "Il denaro torna al tuo metodo di pagamento originale, di solito entro 5-10 giorni lavorativi. Il fornitore di pagamenti invia una propria ricevuta. Il tuo spazio di lavoro resta nel piano Free, a meno che tu non lo abbia eliminato come parte del recesso.",
            ),
            facts=(("Contratto", "Portfyl {plan}"), ("Ordinato il", "{order_date}"), ("Recesso ricevuto", "{datetime}"), ("Rimborso", "{amount}")),
            note="Domande? Scrivi a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.PAYMENT_FAILED: EmailContent(
            subject="Il pagamento di Portfyl non è andato a buon fine",
            preheader="Aggiorna il metodo di pagamento per mantenere il piano {plan}.",
            heading="Non siamo riusciti ad addebitare il tuo metodo di pagamento",
            paragraphs=(
                "L'ultimo pagamento del tuo piano **{plan}** di Portfyl non è andato a buon fine. Il piano resta attivo fino al **{date}** mentre il fornitore di pagamenti riprova.",
                "Per mantenere il piano, aggiorna il metodo di pagamento entro quella data. Dopo, lo spazio di lavoro passerà al piano Free. Non viene eliminato nulla.",
            ),
            button="Aggiorna il metodo di pagamento",
            note="Hai già risolto? Allora puoi ignorare questa e-mail.",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_CONFIRMED: EmailContent(
            subject="Portfyl {plan}: conferma del tuo contratto",
            preheader="Prezzo, rinnovo, pulsante di recesso e condizioni in un unico posto.",
            heading="Il tuo contratto è confermato",
            paragraphs=(
                "Grazie per esserti abbonato a Portfyl **{plan}**. Questa e-mail conferma il "
                "contratto per **{email}**. La inviamo prima che le tue funzioni a pagamento "
                "vengano attivate.",
                "Conservala: contiene ciò che la legge ci impone di confermare per iscritto. Il "
                "venditore è Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Repubblica Ceca "
                "(support@portfyl.com{phone}). La ricevuta di pagamento arriva separatamente dal nostro "
                "partner di pagamento, Link (Stripe), che incassa il pagamento.",
                "Le condizioni d'uso nella versione in vigore al momento del tuo ordine sono allegate a questa e-mail in PDF, in inglese.",
            ),
            facts=(
                ("Contratto", "Portfyl {plan}"),
                ("Prezzo al mese, IVA inclusa", "{price}"),
                ("Ordinato il", "{datetime}"),
                ("Rinnovo", "Ogni mese, finché non annulli"),
                ("Durata minima", "Nessuna"),
                ("Condizioni di servizio", "Versione {terms_version}"),
            ),
            sections=(
                EmailSection(
                    heading="Rinnovo e annullamento",
                    paragraphs=(
                        "L'abbonamento si rinnova automaticamente ogni mese allo stesso prezzo "
                        "finché non lo annulli. Non c'è una durata minima. Puoi annullarlo in "
                        "qualsiasi momento nella pagina Piani con il pulsante «Annulla abbonamento»; "
                        "l'annullamento ha effetto alla fine del mese che hai già pagato.",
                    ),
                ),
                EmailSection(
                    heading="Il tuo diritto di recesso",
                    paragraphs=(
                        "Come consumatore puoi recedere da questo contratto entro 14 giorni "
                        "dall'ordine, senza dover fornire alcuna motivazione. Il modo più semplice: "
                        "apri la pagina Piani e premi il pulsante **«Recedi dal contratto qui»** "
                        "nel riepilogo «Il tuo abbonamento» in alto nella pagina. Resta lì per "
                        "tutto il periodo di recesso, anche se nel frattempo annulli l'abbonamento. "
                        "Puoi recedere anche con qualsiasi dichiarazione esplicita inviata a "
                        "support@portfyl.com, ad esempio con il modulo tipo qui sotto.",
                        "Hai chiesto che l'abbonamento iniziasse subito. Se recedi entro i 14 giorni, ti "
                        "rimborsiamo l'intero importo pagato, senza trattenere nulla, sul tuo metodo di "
                        "pagamento originale senza indebito ritardo, al più tardi entro 14 giorni dal "
                        "ricevimento del tuo recesso.",
                        "Puoi esercitare il tuo diritto di recesso anche online all'indirizzo {withdrawal_url}.",
                    ),
                ),
                EmailSection(
                    heading="La tua richiesta di avvio immediato",
                    paragraphs=(
                        "Prima di pagare hai chiesto espressamente di iniziare subito l'abbonamento. Se recedi "
                        "entro i 14 giorni, ti rimborsiamo l'intero importo pagato. Abbiamo registrato questa "
                        "richiesta il **{consent_datetime}** (versione del testo {consent_version}).",
                    ),
                ),
                EmailSection(
                    heading="Modulo tipo di recesso",
                    paragraphs=(
                        "Compila e restituisci il presente modulo solo se desideri recedere dal "
                        "contratto. Il suo utilizzo non è obbligatorio.",
                    ),
                    lines=(
                        "Destinatario: Jakub Zoubek, Brusinková 1983, 252 28 Černošice, Repubblica "
                        "Ceca, e-mail support@portfyl.com",
                        "Con la presente notifico il recesso dal mio contratto di prestazione del "
                        "seguente servizio: abbonamento a pagamento al servizio Portfyl "
                        "(piano: {plan})",
                        "Ordinato il: {order_date}",
                        "Nome del consumatore: ……………",
                        "Indirizzo del consumatore: ……………",
                        "E-mail dell'account Portfyl (facoltativo): {email}",
                        "Data: ……………",
                        "Firma del consumatore (solo se il presente modulo è notificato in versione "
                        "cartacea): ……………",
                    ),
                    boxed=True,
                ),
            ),
            button="Apri la pagina Piani",
            note="A questo contratto si applicano le Condizioni di servizio nella versione in vigore "
            "al momento del tuo ordine (versione {terms_version}). Domande? Scrivi a "
            "support@portfyl.com.",
            link="Leggi le Condizioni di servizio",
            footer_reason="account",
        ),
        EmailKind.SUBSCRIPTION_DOWNGRADED: EmailContent(
            subject="Il tuo piano Portfyl è passato a Free",
            preheader="Il pagamento non è andato a buon fine. I tuoi dati restano.",
            heading="Pagamento non riuscito: l'account è passato a Free",
            paragraphs=(
                "Il pagamento del tuo piano **{plan}** di Portfyl non è andato a buon fine, nemmeno dopo i nuovi tentativi del fornitore di pagamenti. Il periodo di tolleranza è terminato il **{date}**, quindi lo spazio di lavoro di **{email}** è ora sul piano Free.",
                "I tuoi dati restano: portafogli, transazioni e importazioni non vengono eliminati. Sono disattivate solo le funzioni del piano a pagamento.",
                "Per riavere il tuo piano, sceglilo di nuovo nella pagina Piani e paga con un metodo di pagamento funzionante.",
            ),
            button="Ripristina il piano",
            note="Domande? Scrivi a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.ACCOUNT_RESTRICTED: EmailContent(
            subject="Il tuo account Portfyl è stato limitato",
            preheader="Perché lo abbiamo fatto e come puoi opporti.",
            heading="Il tuo account è stato limitato",
            paragraphs=(
                "Il **{date}** abbiamo bloccato l'account Portfyl **{email}**. Non puoi più "
                "accedere e le tue sessioni attive sono state chiuse. Per questo motivo non "
                "abbiamo eliminato i tuoi dati.",
                "**Fatti e motivi:** {reason}",
                "**Base giuridica:** articolo 15.2 delle Condizioni di servizio, insieme "
                "all'articolo 10 se hai violato le regole d'uso, oppure un'esigenza di sicurezza o "
                "un obbligo di legge. La decisione è stata presa da una persona; non è stata "
                "adottata con mezzi automatizzati.",
            ),
            bullets=(
                "**Opporti alla decisione:** scrivi a support@portfyl.com e spiegaci perché "
                "ritieni che sia errata. Esaminiamo ogni opposizione e rispondiamo senza "
                "indebito ritardo.",
                "**Altre vie:** puoi rivolgerti anche a un organismo di risoluzione extragiudiziale "
                "delle controversie o a un giudice. Queste vie restano aperte per te, "
                "qualunque sia la nostra decisione.",
                "**I tuoi dati:** puoi chiederci un'esportazione dei tuoi dati (articolo 8.6 delle "
                "condizioni).",
            ),
            note="Domande su questo? Scrivi a support@portfyl.com.",
            footer_reason="account",
        ),
        EmailKind.WELCOME_TIPS: EmailContent(
            subject="Tre consigli per iniziare con Portfyl",
            preheader="Importazione, allocazione e dividendi in pochi minuti.",
            heading="Benvenuto su Portfyl",
            paragraphs=("Grazie per esserti registrato. Tre piccoli consigli per sfruttare al meglio Portfyl:",),
            bullets=(
                "**Importa il tuo storico.** Carica un'esportazione del tuo broker nella pagina Importa. "
                "Vedi un'anteprima prima che venga salvato qualsiasi dato.",
                "**Controlla la tua allocazione.** La pagina Allocazione mostra come è suddiviso il tuo portafoglio.",
                "**Segui i tuoi dividendi.** La pagina Dividendi elenca quelli che hai ricevuto e quelli in arrivo.",
            ),
            button="Apri Portfyl",
            note="Ricevi questa e-mail solo perché hai scelto di ricevere i consigli di Portfyl.",
            link="Annulla l'iscrizione a queste e-mail",
            footer_reason="lifecycle",
        ),
        EmailKind.IMPORT_NUDGE: EmailContent(
            subject="Il tuo portafoglio Portfyl è ancora vuoto",
            preheader="L'importazione richiede circa un minuto.",
            heading="Pronto a vedere il tuo portafoglio?",
            paragraphs=(
                "Ti sei registrato qualche giorno fa, ma il tuo spazio di lavoro non contiene ancora "
                "transazioni. L'importazione richiede circa un minuto: scarica lo storico dal tuo broker e "
                "caricalo nella pagina Importa. Vedi un'anteprima prima che venga salvato qualsiasi dato.",
                "Non hai un file a portata di mano? Puoi prima dare un'occhiata con dati dimostrativi.",
            ),
            button="Importa le mie transazioni",
            note="Ricevi questa e-mail solo perché hai scelto di ricevere i consigli di Portfyl.",
            link="Annulla l'iscrizione a queste e-mail",
            footer_reason="lifecycle",
        ),
        EmailKind.TRIAL_ENDING: EmailContent(
            subject="La tua prova di Portfyl Pro termina il {date}",
            preheader="Scegli un piano per mantenere le funzioni Pro.",
            heading="La tua prova Pro sta per terminare",
            paragraphs=(
                "La tua prova gratuita di Pro termina il **{date}**. Dopo quella data il tuo spazio di "
                "lavoro passa al piano Free. Non viene eliminato nulla.",
                "Per mantenere le funzioni Pro, scegli un piano prima di allora. La prova non richiede "
                "carta, quindi non ti verrà addebitato nulla se non fai niente.",
            ),
            button="Vedi i piani",
            note="Ricevi questa e-mail solo perché hai scelto di ricevere i promemoria di Portfyl.",
            link="Annulla l'iscrizione a queste e-mail",
            footer_reason="lifecycle",
        ),
    },
    footer_reasons={
        "account": "Ricevi questa e-mail perché riguarda il tuo account Portfyl.",
        "address": "Ricevi questa e-mail perché qualcuno ha inserito questo indirizzo su Portfyl.",
        "lifecycle": "Hai scelto di ricevere consigli e promemoria da Portfyl (Jakub Zoubek, Brusinková 1983, "
        "252 28 Černošice, Repubblica Ceca). Puoi interromperli in qualsiasi momento con il link di annullamento sopra.",
    },
    footer_help="Hai bisogno di aiuto? support@portfyl.com",
    unknown_device="Dispositivo sconosciuto",
    unknown_country="Sconosciuto",
    refund_full_amount="L'intero importo pagato",
    phone_label="tel.",
    decimal_separator=",",
    months=(
        "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre",
    ),
    date_pattern="{day} {month} {year}",
    datetime_pattern="{date}, {time} UTC",
)
