// The public roadmap on the "What's new" page, edited by hand. Write for
// investors, not engineers: what the user will be able to do. User-visible
// features only: no infrastructure, no legal or compliance internals, no
// dates, no prices. It is a direction, not a commitment (the page says so);
// the owner approves the wording. lib/roadmap.test.js checks the shape.
//
//   status  "in-progress" | "planned" | "done" (list the in-progress ones
//           first, done last: the page shows the items in this order)
//   title   English headline
//   body    English text (1-2 sentences)
//   cs, de, es, fr, it, nl, pl, pt
//           { title, body } in each other app language (every code in
//           i18n/languages.js except en). Like the changelog, long-form content
//           is not run through the UI dictionaries (i18n/messages), so each
//           language has its own text here. Use the same names as the app's
//           menus (Allokation, Bargeld, ...). No native speaker has reviewed this
//           wording, so no text may claim that it was.
//
// To retire an item, delete it; to finish one, set its status to "done" and
// add the matching entry to lib/changelog.js.

export const ROADMAP_STATUSES = Object.freeze(["in-progress", "planned", "done"]);

export const ROADMAP = Object.freeze([
  {
    status: "planned",
    title: "Invite friends, earn Pro time",
    body: "Share your personal invite code. When a friend you invited becomes a paying customer, you earn a month of Pro. You only see how many people joined, never who.",
    cs: {
      title: "Pozvěte přátele a získejte čas v tarifu Pro",
      body: "Sdílejte svůj osobní pozvánkový kód. Když se pozvaný přítel stane platícím zákazníkem, získáte měsíc tarifu Pro. Uvidíte jen počet lidí, kteří se přidali, nikdy kdo to byl.",
    },
    de: {
      title: "Freunde einladen, Pro-Zeit verdienen",
      body: "Teilen Sie Ihren persönlichen Einladungscode. Wird ein eingeladener Freund zahlender Kunde, erhalten Sie einen Monat Pro. Sie sehen nur, wie viele Personen beigetreten sind, nie wer.",
    },
    es: {
      title: "Invita a tus amigos y gana tiempo de Pro",
      body: "Comparte tu código de invitación personal. Cuando un amigo al que invitaste se convierta en cliente de pago, ganarás un mes de Pro. Solo verás cuántas personas se unieron, nunca quiénes.",
    },
    fr: {
      title: "Invitez des amis, gagnez du temps Pro",
      body: "Partagez votre code d'invitation personnel. Lorsqu'un ami que vous avez invité devient client payant, vous gagnez un mois de Pro. Vous voyez seulement combien de personnes ont rejoint, jamais lesquelles.",
    },
    it: {
      title: "Invita gli amici e guadagna tempo Pro",
      body: "Condividi il tuo codice invito personale. Quando un amico che hai invitato diventa cliente pagante, ottieni un mese di Pro. Vedi solo quante persone si sono unite, mai chi sono.",
    },
    nl: {
      title: "Nodig vrienden uit en verdien Pro-tijd",
      body: "Deel je persoonlijke uitnodigingscode. Wanneer een vriend die je hebt uitgenodigd betalend klant wordt, verdien je een maand Pro. Je ziet alleen hoeveel mensen zich hebben aangesloten, nooit wie.",
    },
    pl: {
      title: "Zaproś znajomych i zyskaj czas w Pro",
      body: "Udostępnij swój osobisty kod zaproszenia. Gdy zaproszony znajomy zostanie płacącym klientem, zyskasz miesiąc Pro. Zobaczysz tylko, ile osób dołączyło, nigdy kto.",
    },
    pt: {
      title: "Convide amigos e ganhe tempo Pro",
      body: "Partilhe o seu código de convite pessoal. Quando um amigo que convidou se tornar cliente pagante, ganha um mês de Pro. Só vê quantas pessoas se juntaram, nunca quem.",
    },
  },
  {
    status: "planned",
    title: "Weekly or monthly summary by e-mail",
    body: "A short summary of how your portfolio did, every week or every month, as you prefer. It is optional and stays off until you turn it on.",
    cs: {
      title: "Týdenní nebo měsíční přehled e-mailem",
      body: "Krátké shrnutí, jak se vašemu portfoliu dařilo, každý týden nebo měsíc podle toho, co si vyberete. Je volitelné a zůstane vypnuté, dokud ho sami nezapnete.",
    },
    de: {
      title: "Wöchentliche oder monatliche Übersicht per E-Mail",
      body: "Eine kurze Zusammenfassung, wie sich Ihr Portfolio entwickelt hat, jede Woche oder jeden Monat, ganz wie Sie möchten. Sie ist optional und bleibt aus, bis Sie sie einschalten.",
    },
    es: {
      title: "Resumen semanal o mensual por e-mail",
      body: "Un breve resumen de cómo le fue a tu cartera, cada semana o cada mes, como prefieras. Es opcional y permanece desactivado hasta que lo actives.",
    },
    fr: {
      title: "Résumé hebdomadaire ou mensuel par e-mail",
      body: "Un court résumé de la performance de votre portefeuille, chaque semaine ou chaque mois, selon votre préférence. Il est facultatif et reste désactivé tant que vous ne l'activez pas.",
    },
    it: {
      title: "Riepilogo settimanale o mensile via e-mail",
      body: "Un breve riepilogo di come è andato il tuo portafoglio, ogni settimana o ogni mese, come preferisci. È facoltativo e resta disattivato finché non lo attivi.",
    },
    nl: {
      title: "Wekelijks of maandelijks overzicht per e-mail",
      body: "Een kort overzicht van hoe je portefeuille het deed, elke week of elke maand, zoals je wilt. Het is optioneel en blijft uit totdat je het aanzet.",
    },
    pl: {
      title: "Tygodniowe lub miesięczne podsumowanie e-mailem",
      body: "Krótkie podsumowanie tego, jak poradził sobie Twój portfel, co tydzień lub co miesiąc, zależnie od Twojego wyboru. Jest opcjonalne i pozostaje wyłączone, dopóki go nie włączysz.",
    },
    pt: {
      title: "Resumo semanal ou mensal por e-mail",
      body: "Um breve resumo de como correu a sua carteira, todas as semanas ou todos os meses, como preferir. É opcional e fica desativado até o ativar.",
    },
  },
  {
    status: "planned",
    title: "Optional helpful e-mails",
    body: "A short welcome, a reminder if your first import is not finished and a heads-up before your free trial ends. They stay off unless you turn them on.",
    cs: {
      title: "Volitelné užitečné e-maily",
      body: "Krátké uvítání, připomínka, když máte nedokončený první import, a upozornění před koncem zkušební doby zdarma. Zůstanou vypnuté, dokud je sami nezapnete.",
    },
    de: {
      title: "Optionale hilfreiche E-Mails",
      body: "Eine kurze Begrüßung, eine Erinnerung, falls Ihr erster Import nicht abgeschlossen ist, und ein Hinweis vor dem Ende Ihrer kostenlosen Testphase. Sie bleiben aus, solange Sie sie nicht einschalten.",
    },
    es: {
      title: "E-mails útiles opcionales",
      body: "Una breve bienvenida, un recordatorio si no has terminado tu primera importación y un aviso antes de que termine tu prueba gratuita. Permanecen desactivados salvo que los actives.",
    },
    fr: {
      title: "E-mails utiles facultatifs",
      body: "Un court message de bienvenue, un rappel si votre premier import n'est pas terminé et un avertissement avant la fin de votre essai gratuit. Ils restent désactivés tant que vous ne les activez pas.",
    },
    it: {
      title: "E-mail utili facoltative",
      body: "Un breve benvenuto, un promemoria se la tua prima importazione non è terminata e un avviso prima della fine della prova gratuita. Restano disattivate finché non le attivi.",
    },
    nl: {
      title: "Optionele handige e-mails",
      body: "Een korte welkomstmail, een herinnering als je eerste import niet is afgerond en een seintje voordat je gratis proefperiode afloopt. Ze blijven uit, tenzij je ze aanzet.",
    },
    pl: {
      title: "Opcjonalne pomocne e-maile",
      body: "Krótkie powitanie, przypomnienie, gdy Twój pierwszy import nie jest dokończony, oraz zawiadomienie przed końcem bezpłatnego okresu próbnego. Pozostają wyłączone, dopóki ich nie włączysz.",
    },
    pt: {
      title: "E-mails úteis opcionais",
      body: "Uma breve mensagem de boas-vindas, um lembrete se a sua primeira importação não estiver concluída e um aviso antes de terminar o seu período experimental gratuito. Ficam desativados a menos que os ative.",
    },
  },
  {
    status: "planned",
    title: "More brokers",
    body: "Support for more brokers, in the order people ask for them. If yours is missing, tell us during setup so it counts.",
    cs: {
      title: "Další brokeři",
      body: "Podpora dalších brokerů v pořadí, v jakém o ně lidé žádají. Pokud ten váš chybí, napište nám to při nastavení, ať se započítá.",
    },
    de: {
      title: "Weitere Broker",
      body: "Unterstützung für weitere Broker, in der Reihenfolge, in der Nutzer danach fragen. Fehlt Ihrer, sagen Sie es uns bei der Einrichtung, damit er mitzählt.",
    },
    es: {
      title: "Más brokers",
      body: "Compatibilidad con más brokers, en el orden en que la gente los pide. Si falta el tuyo, avísanos durante la configuración para que cuente.",
    },
    fr: {
      title: "Davantage de brokers",
      body: "Prise en charge d'autres brokers, dans l'ordre où les utilisateurs les demandent. Si le vôtre manque, dites-le-nous lors de la configuration pour qu'il soit pris en compte.",
    },
    it: {
      title: "Altri broker",
      body: "Supporto per altri broker, nell'ordine in cui vengono richiesti. Se il tuo manca, faccelo sapere durante la configurazione, così verrà conteggiato.",
    },
    nl: {
      title: "Meer brokers",
      body: "Ondersteuning voor meer brokers, in de volgorde waarin mensen erom vragen. Ontbreekt de jouwe, laat het ons weten tijdens het instellen, zodat hij meetelt.",
    },
    pl: {
      title: "Więcej brokerów",
      body: "Obsługa kolejnych brokerów, w kolejności, w jakiej użytkownicy o nie proszą. Jeśli Twojego brakuje, daj nam znać podczas konfiguracji, aby został uwzględniony.",
    },
    pt: {
      title: "Mais brokers",
      body: "Suporte para mais brokers, pela ordem em que as pessoas os pedem. Se o seu não estiver na lista, diga-nos durante a configuração para que conte.",
    },
  },
  {
    status: "done",
    title: "All portfolios in one view",
    body: "Pick All portfolios in the portfolio switcher to see Dashboard, Allocation, Transactions and Cash for every portfolio together.",
    cs: {
      title: "Všechna portfolia v jednom pohledu",
      body: "V přepínači portfolií zvolte Všechna portfolia a uvidíte Dashboard, Alokaci, Transakce i Hotovost za všechna portfolia najednou.",
    },
    de: {
      title: "Alle Portfolios in einer Ansicht",
      body: "Wählen Sie im Portfolio-Umschalter „Alle Portfolios“, um Dashboard, Allokation, Transaktionen und Bargeld aller Portfolios zusammen zu sehen.",
    },
    es: {
      title: "Todas las carteras en una sola vista",
      body: "Elige Todas las carteras en el selector de carteras para ver Dashboard, Asignación, Transacciones y Efectivo de todas las carteras juntas.",
    },
    fr: {
      title: "Tous les portefeuilles dans une seule vue",
      body: "Choisissez Tous les portefeuilles dans le sélecteur de portefeuille pour voir Dashboard, Répartition, Transactions et Liquidités de tous vos portefeuilles ensemble.",
    },
    it: {
      title: "Tutti i portafogli in una sola vista",
      body: "Scegli Tutti i portafogli nel selettore dei portafogli per vedere Dashboard, Allocazione, Transazioni e Liquidità di tutti i portafogli insieme.",
    },
    nl: {
      title: "Alle portefeuilles in één overzicht",
      body: "Kies Alle portefeuilles in de portefeuilleschakelaar om Dashboard, Allocatie, Transacties en Contanten van alle portefeuilles samen te zien.",
    },
    pl: {
      title: "Wszystkie portfele w jednym widoku",
      body: "Wybierz Wszystkie portfele w przełączniku portfeli, aby zobaczyć Dashboard, Alokację, Transakcje i Gotówkę wszystkich portfeli razem.",
    },
    pt: {
      title: "Todas as carteiras numa só vista",
      body: "Escolha Todas as carteiras no seletor de carteiras para ver Dashboard, Alocação, Transações e Liquidez de todas as carteiras em conjunto.",
    },
  },
]);

// The item's text in `language`: its own block when it has one, otherwise
// English (the source text). Same rule as the changelog.
export function localizedRoadmapItem(item, language) {
  const text = language !== "en" && item[language]?.title ? item[language] : item;
  return { title: text.title, body: text.body };
}
