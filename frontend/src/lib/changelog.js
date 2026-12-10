// The "What's new" page's content, edited by hand. To announce a change, add an
// entry at the TOP of CHANGELOG (newest first) and write it for investors, not
// engineers: what the user can now do, no internal names, no infrastructure,
// no URLs. lib/changelog.test.js checks the shape.
//
//   date   YYYY-MM-DD of the release
//   tag    "new" | "improved" | "security"
//   title  English headline
//   body   English text (1-2 sentences)
//   cs     Czech { title, body }. Long-form content is not run through the UI
//          dictionaries (i18n/messages): Czech has its own text and every other
//          language shows the English one, as the legal pages do.
//
// The sidebar dot (components/layout/ChangelogDot.jsx) lights up while the
// newest date is later than the one stored under CHANGELOG_SEEN_KEY.

export const CHANGELOG_SEEN_KEY = "portfyl_changelog_seen";
const SEEN_EVENT = "portfyl:changelog-seen";

export const CHANGELOG = Object.freeze([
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
    body: "Settings now lists the devices you are signed in on, and you can sign out of any one of them. We e-mail you when someone signs in from a device we do not recognise, and idle sessions end on their own.",
    cs: {
      title: "Přehled zařízení, kde jste přihlášeni",
      body: "Nastavení teď ukazuje zařízení, na kterých jste přihlášeni, a každé z nich můžete odhlásit. Když se někdo přihlásí z neznámého zařízení, pošleme vám e-mail a nečinná přihlášení po čase sama skončí.",
    },
  },
  {
    date: "2026-11-29",
    tag: "new",
    title: "My year in Portfyl",
    body: "The Dashboard can now show a shareable summary card of your year, so you can look back at how your portfolio did.",
    cs: {
      title: "Můj rok v Portfylu",
      body: "Dashboard teď umí zobrazit sdílitelnou kartu shrnující váš rok, abyste se mohli ohlédnout, jak se portfoliu dařilo.",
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

export function latestChangelogDate(entries = CHANGELOG) {
  return entries.reduce((latest, { date }) => (date > latest ? date : latest), "");
}

function readSeen() {
  try {
    return localStorage.getItem(CHANGELOG_SEEN_KEY) ?? "";
  } catch {
    return null; // Storage blocked: stay quiet rather than nag on every visit.
  }
}

export function hasUnseenChangelog(entries = CHANGELOG) {
  const seen = readSeen();
  if (seen === null) return false;
  return latestChangelogDate(entries) > seen;
}

export function markChangelogSeen(entries = CHANGELOG) {
  try {
    localStorage.setItem(CHANGELOG_SEEN_KEY, latestChangelogDate(entries));
  } catch {
    // Storage blocked: the dot simply stays hidden (see hasUnseenChangelog).
  }
  window.dispatchEvent(new Event(SEEN_EVENT));
}

// Subscribe to "seen" changes made here or in another tab.
export function subscribeChangelogSeen(callback) {
  const onStorage = (event) => {
    if (event.key === null || event.key === CHANGELOG_SEEN_KEY) callback();
  };
  window.addEventListener(SEEN_EVENT, callback);
  window.addEventListener("storage", onStorage);
  return () => {
    window.removeEventListener(SEEN_EVENT, callback);
    window.removeEventListener("storage", onStorage);
  };
}
