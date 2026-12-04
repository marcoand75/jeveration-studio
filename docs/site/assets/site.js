// Solo miglioramento progressivo: senza questo file la pagina resta completa (tema e lingua di default validi).
(function () {
  var root = document.documentElement;

  // lingua: toggle IT/EN con localStorage, nessun reindirizzamento automatico
  var langBtn = document.getElementById('langBtn');
  function setLang(lang) {
    root.lang = lang;
    try { localStorage.setItem('jev_lang', lang); } catch (e) {}
    if (langBtn) {
      langBtn.querySelectorAll('[data-lang-code]').forEach(function (code) {
        code.classList.toggle('is-current', code.getAttribute('data-lang-code') === lang);
      });
    }
  }
  var savedLang = null;
  try { savedLang = localStorage.getItem('jev_lang'); } catch (e) {}
  setLang(savedLang === 'en' ? 'en' : 'it');
  if (langBtn) {
    langBtn.addEventListener('click', function () {
      setLang(root.lang === 'it' ? 'en' : 'it');
    });
  }

  // tema
  var themeBtn = document.getElementById('themeBtn');
  if (themeBtn) {
    var sync = function () { themeBtn.setAttribute('aria-pressed', String(root.dataset.theme === 'dark')); };
    themeBtn.hidden = false;
    sync();
    themeBtn.addEventListener('click', function () {
      root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('jev_theme', root.dataset.theme); } catch (e) {}
      sync();
    });
  }

  // menu mobile
  var menuBtn = document.getElementById('menuBtn');
  if (menuBtn) {
    var links = document.getElementById('navLinks');
    menuBtn.addEventListener('click', function () { links.classList.toggle('open'); });
  }

  // reveal (solo ciò che sta sotto la piega)
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (still || !('IntersectionObserver' in window)) return;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add('visible'); io.unobserve(e.target); }
    });
  });
  document.querySelectorAll('.reveal, .reveal-stagger').forEach(function (el) {
    if (el.getBoundingClientRect().top > innerHeight) { el.classList.add('pending'); io.observe(el); }
    else el.classList.add('visible');
  });
})();