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
//   cs      Czech { title, body }. Like the changelog, long-form content is not
//           run through the UI dictionaries (i18n/messages): Czech has its own
//           text and every other language shows the English one.
//
// To retire an item, delete it; to finish one, set its status to "done" and
// add the matching entry to lib/changelog.js.

export const ROADMAP_STATUSES = Object.freeze(["in-progress", "planned", "done"]);

export const ROADMAP = Object.freeze([
  {
    status: "in-progress",
    title: "Invite friends, earn Pro time",
    body: "Share your personal invite code. When a friend you invited becomes a paying customer, you earn a month of Pro. You only see how many people joined, never who.",
    cs: {
      title: "Pozvěte přátele a získejte čas v tarifu Pro",
      body: "Sdílejte svůj osobní pozvánkový kód. Když se pozvaný přítel stane platícím zákazníkem, získáte měsíc tarifu Pro. Uvidíte jen počet lidí, kteří se přidali, nikdy kdo to byl.",
    },
  },
  {
    status: "planned",
    title: "Alerts by e-mail",
    body: "Price and dividend alerts that reach you by e-mail as well as Discord, with settings where you choose which e-mails you want.",
    cs: {
      title: "Upozornění e-mailem",
      body: "Upozornění na cenu a dividendy, která vám přijdou e-mailem a nejen přes Discord, s nastavením, kde si vyberete, které e-maily chcete dostávat.",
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
  },
  {
    status: "planned",
    title: "More brokers",
    body: "Support for more brokers, in the order people ask for them. If yours is missing, tell us during setup so it counts.",
    cs: {
      title: "Další brokeři",
      body: "Podpora dalších brokerů v pořadí, v jakém o ně lidé žádají. Pokud ten váš chybí, napište nám to při nastavení, ať se započítá.",
    },
  },
  {
    status: "planned",
    title: "Dividend goals and scenarios",
    body: "Set a yearly dividend income goal and see how different amounts of saving and reinvesting could move you towards it.",
    cs: {
      title: "Dividendové cíle a scénáře",
      body: "Nastavte si cíl ročního dividendového příjmu a zjistěte, jak by se k němu mohly přiblížit různé částky spoření a reinvestice.",
    },
  },
  {
    status: "planned",
    title: "Wording checked by native speakers",
    body: "Portfyl speaks nine languages today. We want people who speak each one natively to read the wording and make it sound natural.",
    cs: {
      title: "Texty zkontrolované rodilými mluvčími",
      body: "Portfyl dnes mluví devíti jazyky. Chceme, aby texty prošli lidé, pro které je daný jazyk mateřský, a zněly přirozeně.",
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
  },
]);

// The item's text in `language`: Czech has its own block, everything else
// (and a Czech item without one) reads in English. Same rule as the changelog.
export function localizedRoadmapItem(item, language) {
  const text = language === "cs" && item.cs ? item.cs : item;
  return { title: text.title, body: text.body };
}
