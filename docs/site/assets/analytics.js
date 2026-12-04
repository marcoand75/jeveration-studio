// Google Tag Manager / Google Analytics 4 — attivi solo dopo consenso.
// Slot (meta nel <head>):
//   <meta name="jeveration-gtm" content="GTM-XXXXXXXXXX">   (Google Tag Manager)
//   <meta name="jeveration-ga4" content="G-XXXXXXXXXX">     (GA4 diretto, opzionale)
// Con placeholder/vuoto non viene caricato nulla e il banner non appare.
(function () {
  var gtmMeta = document.querySelector('meta[name="jeveration-gtm"]');
  var gaMeta = document.querySelector('meta[name="jeveration-ga4"]');
  var gtm = gtmMeta ? (gtmMeta.content || '').trim() : '';
  var ga = gaMeta ? (gaMeta.content || '').trim() : '';

  var gtmValid = /^GTM-[A-Z0-9]+$/.test(gtm);
  var gaValid = /^G-[A-Z0-9]{6,}$/.test(ga) && ga !== 'G-XXXXXXXXXX';
  var valid = gtmValid || gaValid;

  var KEY = 'jev_consent';
  var consent = null;
  try { consent = localStorage.getItem(KEY); } catch (e) {}

  var banner = document.getElementById('consent');
  var loaded = false;

  function loadTags() {
    if (!valid || loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };

    if (gtmValid) {
      var s = document.createElement('script');
      s.async = true;
      s.src = 'https://www.googletagmanager.com/gtm.js?id=' + encodeURIComponent(gtm);
      document.head.appendChild(s);
    }
    if (gaValid) {
      var g = document.createElement('script');
      g.async = true;
      g.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(ga);
      document.head.appendChild(g);
      gtag('js', new Date());
      gtag('config', ga, { anonymize_ip: true, allow_google_signals: false });
    }
  }

  function store(value) {
    try { localStorage.setItem(KEY, value); } catch (e) {}
  }

  if (!valid) return;                       // placeholder o vuoto: nessun tracker, nessun banner
  if (consent === 'accepted') { loadTags(); return; }
  if (consent === 'rejected') return;

  if (banner) {
    banner.hidden = false;
    var accept = document.getElementById('consentAccept');
    var reject = document.getElementById('consentReject');
    if (accept) accept.addEventListener('click', function () { store('accepted'); banner.hidden = true; loadTags(); });
    if (reject) reject.addEventListener('click', function () { store('rejected'); banner.hidden = true; });
  }
})();