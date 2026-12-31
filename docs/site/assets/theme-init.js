/* Early zero-FOUC theme & language init for Jeveration Studio site */
(function () {
  try {
    var q = new URLSearchParams(location.search);
    var t = q.get("theme") || localStorage.getItem("jev.site.theme");
    if (t === "light" || t === "dark") {
      document.documentElement.setAttribute("data-theme", t);
    } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) {
      document.documentElement.setAttribute("data-theme", "light");
    } else {
      document.documentElement.setAttribute("data-theme", "dark");
    }
    var l = q.get("lang") || localStorage.getItem("jev.site.lang");
    if (l === "it" || l === "en") document.documentElement.lang = l;
  } catch (_) {}
})();
