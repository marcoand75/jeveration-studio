// Jeveration Studio — JS condiviso (solo miglioramento progressivo).
// Init: tab → nav → contatori → reveal → lightbox → lingua → tema.
(function () {
  var PREFIX = 'jev';
  var root = document.documentElement;
  var D = window.DICT || { it: {}, en: {} };

  function t(key) {
    var lang = root.lang === 'en' ? 'en' : 'it';
    return (D[lang] && D[lang][key]) || (D.it && D.it[key]) || key;
  }

  // ---- Tab / sottotab (§6.6) ----
  function initTabs() {
    document.querySelectorAll('[data-tabs]').forEach(function (wrap) {
      var btns = wrap.querySelectorAll('.tab-btn');
      var panels = wrap.querySelectorAll('.tab-panel');
      function activate(name) {
        btns.forEach(function (b) { b.classList.toggle('active', b.getAttribute('data-tab') === name); b.setAttribute('aria-selected', String(b.getAttribute('data-tab') === name)); });
        panels.forEach(function (p) { p.classList.toggle('active', p.getAttribute('data-tab') === name); });
      }
      btns.forEach(function (b, i) {
        b.addEventListener('click', function () { activate(b.getAttribute('data-tab')); });
        b.addEventListener('keydown', function (e) {
          if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
          e.preventDefault();
          var n = (i + (e.key === 'ArrowRight' ? 1 : -1) + btns.length) % btns.length;
          btns[n].focus(); activate(btns[n].getAttribute('data-tab'));
        });
      });
    });
  }

  // ---- Nav mobile + lingua + tema (§5) ----
  function initNav() {
    var header = document.getElementById('site-header');
    var btn = document.getElementById('menuToggle');
    var links = document.getElementById('navLinks');
    var label = btn && btn.querySelector('.menu-label');

    function setMenu(open) {
      if (!btn || !links) return;
      links.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
      btn.setAttribute('aria-label', open ? t('nav.close') : t('nav.open'));
      if (label) label.textContent = open ? t('nav.close') : t('nav.menu');
      var path = btn.querySelector('path');
      if (path) path.setAttribute('d', open ? 'M6 6l12 12M18 6L6 18' : 'M4 7h16M4 12h16M4 17h16');
      if (!open) btn.focus({ preventScroll: true });
    }
    if (btn && links) {
      btn.hidden = false;
      btn.addEventListener('click', function () { setMenu(!links.classList.contains('open')); });
      links.querySelectorAll('a').forEach(function (a) { a.addEventListener('click', function () { setMenu(false); }); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && links.classList.contains('open')) setMenu(false); });
      document.addEventListener('click', function (e) { if (links.classList.contains('open') && header && !header.contains(e.target)) setMenu(false); });
      window.addEventListener('resize', function () { if (innerWidth >= 981 && links.classList.contains('open')) setMenu(false); });
    }

    var langBtn = document.getElementById('langBtn');
    if (langBtn) {
      langBtn.hidden = false;
      langBtn.addEventListener('click', function () { setLang(root.lang === 'it' ? 'en' : 'it'); });
    }
    var themeBtn = document.getElementById('themeBtn');
    if (themeBtn) {
      themeBtn.hidden = false;
      themeBtn.addEventListener('click', function () {
        root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
        try { localStorage.setItem(PREFIX + '_theme', root.dataset.theme); } catch (e) {}
        themeBtn.setAttribute('aria-pressed', String(root.dataset.theme === 'dark'));
        root.dispatchEvent(new CustomEvent(PREFIX + ':themechange', { detail: { theme: root.dataset.theme } }));
      });
      themeBtn.setAttribute('aria-pressed', String(root.dataset.theme === 'dark'));
    }
  }

  function setLang(lang) {
    root.lang = lang;
    try { localStorage.setItem(PREFIX + '_lang', lang); } catch (e) {}
    applyLang();
    root.dispatchEvent(new CustomEvent(PREFIX + ':languagechange', { detail: { lang: lang } }));
  }

  function applyLang() {
    document.querySelectorAll('[data-i18n]').forEach(function (el) { el.textContent = t(el.getAttribute('data-i18n')); });
    document.querySelectorAll('[data-i18n-title]').forEach(function (el) { document.title = t(el.getAttribute('data-i18n-title')); });
    document.querySelectorAll('[data-i18n-description]').forEach(function (el) { el.setAttribute('content', t(el.getAttribute('data-i18n-description'))); });
    document.querySelectorAll('[data-i18n-attr]').forEach(function (el) {
      el.getAttribute('data-i18n-attr').split(';').forEach(function (pair) {
        var i = pair.indexOf(':'); if (i < 0) return;
        el.setAttribute(pair.slice(0, i).trim(), t(pair.slice(i + 1).trim()));
      });
    });
    [['meta[property="og:title"]', 'meta.title'], ['meta[property="og:description"]', 'meta.description'],
     ['meta[name="twitter:title"]', 'meta.title'], ['meta[name="twitter:description"]', 'meta.description']].forEach(function (p) {
      var el = document.querySelector(p[0]); if (el) el.setAttribute('content', t(p[1]));
    });
    var menuLabel = document.querySelector('#menuToggle .menu-label');
    if (menuLabel) menuLabel.textContent = t('nav.menu');
  }

  // ---- Contatori (§6.7) ----
  function initCounters() {
    var els = document.querySelectorAll('[data-stat]');
    if (!els.length) return;
    var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    function run(el) {
      var target = parseInt((el.getAttribute('data-count') || el.textContent).replace(/[^0-9]/g, ''), 10);
      if (isNaN(target)) return;
      if (reduce) { el.textContent = target; return; }
      var start = performance.now(), dur = 900;
      function step(now) {
        var p = Math.min(1, (now - start) / dur);
        el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
        if (p < 1) requestAnimationFrame(step); else el.textContent = target;
      }
      requestAnimationFrame(step);
    }
    if (!('IntersectionObserver' in window)) { els.forEach(run); return; }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { run(e.target); io.unobserve(e.target); } });
    });
    els.forEach(function (el) { io.observe(el); });
  }

  // ---- Reveal (§6) ----
  function initReveals() {
    var els = document.querySelectorAll('.reveal, .reveal-stagger');
    if (matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) {
      els.forEach(function (el) { el.classList.add('visible'); });
      return;
    }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('visible'); io.unobserve(e.target); } });
    });
    els.forEach(function (el) {
      if (el.getBoundingClientRect().top > innerHeight) { el.classList.add('pending'); io.observe(el); }
      else el.classList.add('visible');
    });
  }

  // ---- Lightbox (§6.5) ----
  function initLightbox() {
    var lb = document.getElementById('lightbox');
    if (!lb) {
      lb = document.createElement('div');
      lb.id = 'lightbox'; lb.className = 'lightbox'; lb.hidden = true;
      lb.innerHTML = '<div class="lightbox-backdrop"></div><p class="lightbox-caption"></p>';
      document.body.appendChild(lb);
    }
    var img = document.createElement('img');
    img.className = 'lightbox-image'; img.alt = '';
    lb.insertBefore(img, lb.querySelector('.lightbox-caption'));
    var cap = lb.querySelector('.lightbox-caption');
    function open(src, alt) { img.src = src; img.alt = alt || ''; cap.textContent = alt || ''; lb.hidden = false; document.body.classList.add('lightbox-open'); }
    function close() { lb.hidden = true; document.body.classList.remove('lightbox-open'); }
    document.querySelectorAll('.is-zoomable').forEach(function (el) {
      el.addEventListener('click', function () { open(el.src, el.alt); });
    });
    lb.querySelector('.lightbox-backdrop').addEventListener('click', close);
    lb.addEventListener('click', function (e) { if (e.target === lb) close(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  }

  function init() {
    initTabs();
    initNav();
    initCounters();
    initReveals();
    initLightbox();
    applyLang();
  }

  window.JeverationStudio = {
    language: function () { return root.lang; },
    theme: function () { return root.dataset.theme; },
    page: function () { return location.pathname; },
    toggleLanguage: function () { setLang(root.lang === 'it' ? 'en' : 'it'); },
    toggleTheme: function () { root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'; try { localStorage.setItem(PREFIX + '_theme', root.dataset.theme); } catch (e) {} }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();