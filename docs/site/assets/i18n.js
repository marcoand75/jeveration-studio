/* Lightweight IT/EN switcher for Jeveration Studio docs site */
(function () {
  "use strict";

  const EXTRA = {
    it: {
      "nav.home": "Panoramica",
      "nav.download": "Download",
      "nav.arch": "Architettura",
      "nav.models": "Modelli",
      "nav.install": "Installazione",
      "nav.api": "API",
      "nav.docs": "Documenti",
      "nav.hub": "← Sito autore",
      "foot.rights": "© 2026 Marco Andreacchio (marcoand75) · PolyForm Noncommercial 1.0.0"
    },
    en: {
      "nav.home": "Overview",
      "nav.download": "Download",
      "nav.arch": "Architecture",
      "nav.models": "Models",
      "nav.install": "Install",
      "nav.api": "API",
      "nav.docs": "Docs",
      "nav.hub": "← Author Hub",
      "foot.rights": "© 2026 Marco Andreacchio (marcoand75) · PolyForm Noncommercial 1.0.0"
    }
  };

  function applyLang(lang) {
    const l = lang === "it" ? "it" : "en";
    document.documentElement.lang = l;
    try { localStorage.setItem("jev.site.lang", l); } catch (_) {}
    const btn = document.getElementById("langToggle");
    if (btn) btn.textContent = l.toUpperCase();
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      const val = EXTRA[l]?.[k];
      if (val) el.textContent = val;
    });
    document.querySelectorAll("[data-en][data-it]").forEach((el) => {
      el.textContent = el.getAttribute(l === "it" ? "data-it" : "data-en");
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    const initial = document.documentElement.lang === "it" ? "it" : "en";
    applyLang(initial);
    const btn = document.getElementById("langToggle");
    if (btn) {
      btn.addEventListener("click", () => {
        applyLang(document.documentElement.lang === "it" ? "en" : "it");
      });
    }
  });
})();
