// Solo miglioramento progressivo: senza questo file la pagina resta completa.
(function () {
  var root = document.documentElement;

  var btn = document.getElementById('themeBtn');
  if (btn) {
    var sync = function () { btn.setAttribute('aria-pressed', String(root.dataset.theme === 'dark')); };
    btn.hidden = false;
    btn.setAttribute('aria-label', root.lang === 'it' ? 'Tema scuro' : 'Dark theme');
    sync();
    btn.addEventListener('click', function () {
      root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('jev_theme', root.dataset.theme); } catch (e) {}
      sync();
    });
  }

  var items = document.querySelectorAll('.reveal');
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (still || !('IntersectionObserver' in window)) return;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.remove('pending'); io.unobserve(e.target); }
    });
  });
  items.forEach(function (el) {
    // nasconde solo ciò che è sotto la piega, e solo se l'observer esiste
    if (el.getBoundingClientRect().top > innerHeight) { el.classList.add('pending'); io.observe(el); }
  });
})();