// The "What's new" page's content, edited by hand. To announce a change, add an
// entry at the TOP of CHANGELOG (newest first) and write it for investors, not
// engineers: what the user can now do, no internal names, no infrastructure,
// no URLs. Only what has already shipped, never plans. lib/changelog.test.js
// checks the shape. The Terms promise that minor changes are announced in these
// release notes, so a user-visible change belongs here.
//
//   date   YYYY-MM-DD of the release
//   tag    "new" | "improved" | "security"
//   title  English headline
//   body   English text (1-2 sentences)
//   cs     Czech { title, body }. Long-form content is not run through the UI
//          dictionaries (i18n/messages): Czech has its own text and every other
//          language shows the English one, as the legal pages do.

export const CHANGELOG = Object.freeze([
  {
    date: "2026-12-18",
    tag: "improved",
    title: "Performance chart: P&L, MWRR and TWRR for the period",
    body: "Hover over the performance chart to see, for the period you picked, your profit or loss in money, the money-weighted return (MWRR), which counts when you deposited, and the time-weighted return (TWRR), which ignores deposits and withdrawals. The period and chart-mode selectors now slide smoothly between options.",
    cs: {
      title: "Graf výkonnosti: zisk, MWRR a TWRR za zvolené období",
      body: "Když v grafu výkonnosti najedete na bod, uvidíte za zvolené období zisk nebo ztrátu v penězích, peněžně vážený výnos (MWRR), který počítá s tím, kdy jste vkládali, a časově vážený výnos (TWRR), který vklady a výběry nezohledňuje. Přepínače období a režimu grafu se nově plynule přesouvají.",
    },
  },
  {
    date: "2026-12-18",
    tag: "improved",
    title: "Faster first load of the dashboard",
    body: "The dashboard opens faster when your prices have to be refreshed, for example on your first visit after a quiet spell.",
    cs: {
      title: "Rychlejší první načtení dashboardu",
      body: "Dashboard se otevře rychleji, když je potřeba obnovit ceny, například při první návštěvě po delší pauze.",
    },
  },
  {
    date: "2026-12-16",
    tag: "improved",
    title: "Analyst ratings show their source and date",
    body: "On a stock's page, the analyst ratings and price targets now say where the data comes from and when it was fetched, and that they are third-party opinions.",
    cs: {
      title: "Hodnocení analytiků uvádí zdroj a datum",
      body: "Na stránce akcie u hodnocení analytiků a cílových cen nově vidíte, odkud data pocházejí a kdy byla načtena, a že jde o názory třetích stran.",
    },
  },
  {
    date: "2026-12-13",
    tag: "improved",
    title: "Last known price when the price provider is down",
    body: "If our price provider stops responding, Portfyl now keeps showing each holding's last known price, with the time it was fetched, for up to 24 hours instead of leaving the price blank.",
    cs: {
      title: "Poslední známá cena, když poskytovatel cen nefunguje",
      body: "Když přestane odpovídat poskytovatel cen, Portfyl u každé pozice nově až 24 hodin ukazuje poslední známou cenu s časem jejího načtení, místo aby cenu nechal prázdnou.",
    },
  },
  {
    date: "2026-12-12",
    tag: "improved",
    title: "Clear status of your Trading 212 import",
    body: "In Settings, the Trading 212 card now shows whether the import is running, waiting for Trading 212's download limit, finished or failed, and when it finished.",
    cs: {
      title: "Přehledný stav importu z Trading 212",
      body: "V Nastavení u propojení s Trading 212 nově vidíte, zda import právě běží, čeká na limit stahování u Trading 212, je dokončen, nebo selhal, a kdy skončil.",
    },
  },
  {
    date: "2026-12-10",
    tag: "new",
    title: "Help & contact with a feedback form",
    body: "The new Help & contact page lets you e-mail us or send a bug report, an idea or a question from inside Portfyl. We aim to reply within 48 hours.",
    cs: {
      title: "Nápověda a kontakt s formulářem pro zpětnou vazbu",
      body: "Na nové stránce Nápověda a kontakt nám můžete napsat e-mail nebo poslat chybu, nápad či dotaz přímo z Portfylu. Ozveme se ideálně do 48 hodin.",
    },
  },
  {
    date: "2026-12-06",
    tag: "improved",
    title: "Change your password and sign-in e-mail yourself",
    body: "Settings now lets you change your password and the e-mail you sign in with. For safety we ask you to confirm your identity first. You can also download your data as CSV files, and the delete-account dialog explains what is erased and how backups are handled.",
    cs: {
      title: "Heslo a přihlašovací e-mail změníte sami",
      body: "V Nastavení teď můžete změnit heslo i e-mail, kterým se přihlašujete. Pro jistotu vás nejdřív požádáme o potvrzení totožnosti. Svá data si také můžete stáhnout jako soubory CSV a dialog pro smazání účtu vysvětluje, co se maže a jak to funguje se zálohami.",
    },
  },
  {
    date: "2026-12-06",
    tag: "improved",
    title: "Undo a deleted transaction, safer notes",
    body: "Deleted a transaction by mistake? The confirmation message now has an Undo button. If a trade note was changed in another tab or device, Portfyl tells you instead of quietly overwriting it.",
    cs: {
      title: "Smazanou transakci jde vrátit, bezpečnější poznámky",
      body: "Smazali jste transakci omylem? Potvrzení nově obsahuje tlačítko Zpět. Pokud byla poznámka k obchodu změněna v jiném okně nebo zařízení, Portfyl vás upozorní, místo aby ji tiše přepsal.",
    },
  },
  {
    date: "2026-12-06",
    tag: "improved",
    title: "Dates in your language, text for charts",
    body: "Dates, numbers and amounts now follow the language you picked in Portfyl. Charts also come with a short text description for screen readers.",
    cs: {
      title: "Data ve vašem jazyce, textový popis grafů",
      body: "Data, čísla a částky se nově řídí jazykem, který si v Portfylu vyberete. Grafy mají také stručný textový popis pro čtečky obrazovky.",
    },
  },
  {
    date: "2026-12-04",
    tag: "new",
    title: "All portfolios in one view",
    body: "Pick All portfolios in the portfolio switcher to see Dashboard, Allocation, Transactions and Cash for every portfolio together. Pages that only make sense for one portfolio tell you so.",
    cs: {
      title: "Všechna portfolia v jednom pohledu",
      body: "V přepínači portfolií zvolte Všechna portfolia a uvidíte Dashboard, Alokaci, Transakce i Hotovost za všechna portfolia najednou. Stránky, které dávají smysl jen pro jedno portfolio, vám to řeknou.",
    },
  },
  {
    date: "2026-12-03",
    tag: "improved",
    title: "Clearer screens when something goes wrong",
    body: "A missing page, a crashed page, a new version of Portfyl or a lost internet connection now each get a calm explanation that your data is safe, instead of a blank screen.",
    cs: {
      title: "Přehlednější obrazovky, když se něco pokazí",
      body: "Chybějící stránka, pád stránky, nová verze Portfylu nebo ztráta připojení k internetu mají nově srozumitelné vysvětlení, že vaše data jsou v bezpečí, místo prázdné obrazovky.",
    },
  },
  {
    date: "2026-12-01",
    tag: "security",
    title: "See where you are signed in",
    body: "Settings now lists the devices you are signed in on, and you can sign out of any one of them. We e-mail you when someone signs in from a device we do not recognise, and sessions you leave idle for 14 days end on their own.",
    cs: {
      title: "Přehled zařízení, kde jste přihlášeni",
      body: "Nastavení teď ukazuje zařízení, na kterých jste přihlášeni, a každé z nich můžete odhlásit. Když se někdo přihlásí z neznámého zařízení, pošleme vám e-mail a přihlášení, která 14 dní nepoužíváte, sama skončí.",
    },
  },
]);

// The entry's text in `language`: Czech has its own block, everything else
// (and a Czech entry without one) reads in English.
export function localizedEntry(entry, language) {
  const text = language === "cs" && entry.cs ? entry.cs : entry;
  return { title: text.title, body: text.body };
}

// [{ month: "2026-12", entries: [...] }], keeping the order of `entries`.
export function groupByMonth(entries) {
  const groups = [];
  for (const entry of entries) {
    const month = entry.date.slice(0, 7);
    const last = groups[groups.length - 1];
    if (last && last.month === month) last.entries.push(entry);
    else groups.push({ month, entries: [entry] });
  }
  return groups;
}
