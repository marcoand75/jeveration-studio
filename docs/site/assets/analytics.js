// Google Analytics 4 — attivo solo dopo consenso e solo con un Measurement ID reale.
// Lo slot è <meta name="jeveration-ga4" content="G-XXXXXXXXXX">: finché resta il
// placeholder (o è vuoto) non viene caricato nulla e il banner non appare.
(function () {
  var meta = document.querySelector('meta[name="jeveration-ga4"]');
  var id = meta ? (meta.content || '').trim() : '';
  var valid = /^G-[A-Z0-9]{6,}$/.test(id) && id !== 'G-XXXXXXXXXX';
  var KEY = 'jev_consent';
  var consent = null;
  try { consent = localStorage.getItem(KEY); } catch (e) {}

  var banner = document.getElementById('consent');
  var loaded = false;

  function loadGA() {
    if (!valid || loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    document.head.appendChild(s);
    gtag('js', new Date());
    gtag('config', id, { anonymize_ip: true, allow_google_signals: false });
  }

  function store(value) {
    try { localStorage.setItem(KEY, value); } catch (e) {}
  }

  if (!valid) return;                       // placeholder o vuoto: nessun tracker, nessun banner
  if (consent === 'accepted') { loadGA(); return; }
  if (consent === 'rejected') return;

  if (banner) {
    banner.hidden = false;
    var accept = document.getElementById('consentAccept');
    var reject = document.getElementById('consentReject');
    if (accept) accept.addEventListener('click', function () { store('accepted'); banner.hidden = true; loadGA(); });
    if (reject) reject.addEventListener('click', function () { store('rejected'); banner.hidden = true; });
  }
})();