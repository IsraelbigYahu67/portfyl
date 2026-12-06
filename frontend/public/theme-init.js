// Apply the saved theme before first paint to avoid a light flash.
// Loaded synchronously from index.html as a same-origin file because the
// production CSP (backend/security_headers.py) forbids inline scripts.
(function () {
  try {
    var t = localStorage.getItem("sb_theme") || "system";
    var dark = t === "dark" || (t === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
    if (dark) {
      var el = document.documentElement;
      el.classList.add("dark");
      el.style.setProperty("--bg", "#020617");
      el.style.background = "#020617";
      var bar = document.querySelector('meta[name="theme-color"]');
      if (bar) bar.setAttribute("content", "#020617");
    }
  } catch (e) {}
})();

// Landing pages only: reserve the room of the "this page is also available in
// ..." bar (pages/Welcome.jsx LanguageSuggestion) before first paint. The bar
// itself appears after mount, since it depends on storage and the browser's
// language; without a reservation it pushes the whole page down (layout shift).
// This mirrors suggestedLanguage() there (themeInit.test.js keeps the two in
// step): the saved choice, else the browser's first language (Slovak reads
// Czech, anything unsupported reads English), unless dismissed this session.
(function () {
  try {
    var el = document.documentElement;
    if (!/^\/(en\/|de\/)?$/.test(location.pathname) || sessionStorage.getItem("portfyl_landing_suggestion_dismissed") === "1") return;
    var supported = ["cs", "en", "de"];
    var preferred = localStorage.getItem("portfyl_landing_language");
    if (supported.indexOf(preferred) < 0) {
      var list = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language];
      var base = String(list[0] || "").toLowerCase().split("-")[0];
      preferred = base === "sk" ? "cs" : supported.indexOf(base) >= 0 ? base : base ? "en" : null;
    }
    if (preferred && preferred !== el.lang) el.setAttribute("data-language-offer", "");
  } catch (e) {}
})();
