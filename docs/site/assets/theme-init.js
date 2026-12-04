// Sincrono nel <head>: evita il lampo del tema sbagliato. Deve restare minimo.
(function () {
  var root = document.documentElement;
  var saved = null;
  try { saved = localStorage.getItem('jev_theme'); } catch (e) {}
  if (saved !== 'dark' && saved !== 'light') {
    saved = matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  }
  root.dataset.theme = saved;
  root.classList.add('js');
})();