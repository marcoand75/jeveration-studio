# SITE_STANDARD.md — Standard per siti statici bilingue su GitHub Pages

> **Base di verità** per creare, aggiornare e normalizzare siti statici senza build.
> Versione: 1.1 — mantenedore: marcoand75. Questo file si copia (o si referenzia) in ogni
> nuova repo di sito. Ogni convenzione nuova entra PRIMA qui, poi si applica al sito.
>
> Changelog: 1.1 — menu mobile: etichetta "Menu" nel markup iniziale, swap solo icona,
> niente focus forzato in apertura. 1.0 — prima versione completa.

---

## 0. Regola madre: sito generale e siti di progetto

- **Sito generale**: la repo `marcoand75.github.io` (es. `marcoand75.github.io`) è l'hub personale.
  Contiene: chi sono, aree tematiche, progetti in evidenza, contatti. È l'unico punto che
  rappresenta la persona.
- **Siti di progetto**: ogni progetto con proprie pagine (es. `marcoand75.github.io/NomeProgetto/`)
  è un sito separato nella sua repo.
- **Regola obbligatoria**: ogni sito di progetto deve avere un **link al sito generale**,
  ben visibile:
  - nella nav, come prima voce dopo il brand: `<a href="https://marcoand75.github.io/">Sito generale</a>`;
  - e nel footer, riga dedicata: `← Torna al sito generale`.
- Il sito generale, in cambio, linka i siti di progetto nelle sezioni "Progetti" e "In evidenza".
- Il sito generale NON dipende dai progetti: deve reggersi da solo anche se i progetti spariscono.

---

## 1. I tre scenari di lavoro

| Scenario | Situazione | Come procedere |
|---|---|---|
| **A. Vergine** | Nessun sito | Parti dalla struttura minima (§2), copia design system (§3), segui §4→§11 in ordine |
| **B. Fuori norma** | Sito esistente senza questo standard | Audit con checklist (§12), poi normalizza UN'AREA PER COMMIT: struttura → lingua → componenti → immagini → SEO → tracking |
| **C. Parzialmente conforme** | Sito con parte delle regole | Audit, completa solo i gap. Se una convenzione locale è migliore, aggiorni PRIMA questo file, poi il sito |

---

## 2. Struttura file standard

```
/
├── index.html            home (obbligatoria)
├── <pagine>.html         una pagina = un file, alla radice
├── 404.html              pagina non trovata (obbligatoria)
├── robots.txt
├── sitemap.xml
├── site.config.json      configurazione (analytics, url, nome)
├── SITE_STANDARD.md      questo file (copiato o referenziato)
├── README.md             documentazione repo
└── assets/
    ├── style.css         design system (token + componenti + tema chiaro/scuro)
    ├── site.js           nav mobile, lingua, tema, contatori, reveal, lightbox, tab
    ├── i18n.js           dizionario IT/EN per chrome (nav, titoli, footer)
    ├── theme-init.js     tema applicato prima del render (sincrono, nel <head>)
    ├── favicon.svg
    └── img/              immagini ottimizzate (nomi ASCII, vedi §8)
```

Regole:

- Nomi file **ASCII-safe, minuscoli, con trattini**: `stampa-3d.html`, mai spazi/accenti.
- Nessun build: i file pubblicati sono i file sorgente.
- `.gitignore`: escludi solo artefatti locali (`_drafts/`, `tmp/`, ecc.).

### 2.1 site.config.json

```json
{
  "site": { "name": "nome-sito", "url": "https://marcoand75.github.io/" },
  "analytics": { "gtm": "GTM-XXXXXXXXXX", "ga4": "G-XXXXXXXXXX" }
}
```

Gli ID non si hardcodano altrove: questo file è il riferimento.

---

## 3. Design system — guida grafica

### 3.1 Token (blocco CSS obbligatorio)

```css
:root {
  color-scheme: dark;
  /* Sfondo e superfici (tema scuro) */
  --bg: #0a0810;        /* sfondo pagina */
  --bg-2: #0f0c18;      /* sfondo secondario (footer, pannelli) */
  --surface: #15121f;   /* card */
  --surface-2: #1c1829; /* hover card, bottoni */
  --surface-3: #241f35; /* superfici elevate */
  /* Bordi */
  --line: #272136; --line-2: #332b4a; --line-3: #413760;
  /* Testo */
  --text: #ece9f5; --text-2: #bdb6d0; --text-dim: #8b81a3; --faint: #5c5478;
  /* Accento (ambra caldo) */
  --accent: #ffa940; --accent-dim: #d98a1f; --accent-ink: #1c1206;
  --accent-soft: rgba(255,169,64,.10); --accent-glow: rgba(255,169,64,.25);
  /* Accento secondario e semantici */
  --teal: #37d4a0; --red: #ff5a45; --amber: #ffcf3f;
  /* Forma */
  --radius: 14px; --radius-sm: 10px; --radius-lg: 24px;
  --shadow: 0 2px 4px rgba(0,0,0,.4), 0 12px 40px rgba(0,0,0,.3);
  --font: "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, Arial, sans-serif;
  --mono: "Cascadia Mono", "JetBrains Mono", ui-monospace, Consolas, monospace;
  --max: 1200px;   /* larghezza massima contenuto */
}
[data-theme="light"] {
  color-scheme: light;
  --bg: #faf7f2; --bg-2: #f3efe7;
  --surface: #ffffff; --surface-2: #f6f2ea; --surface-3: #efe9dd;
  --line: #e5ded0; --line-2: #d8cfc0; --line-3: #c4b8a4;
  --text: #221c14; --text-2: #4c4234; --text-dim: #7a6f5e; --faint: #a79a86;
  --accent: #c2410c; --accent-dim: #9a3412; --accent-ink: #fff7ed;
  --accent-soft: rgba(194,65,12,.10); --accent-glow: rgba(194,65,12,.18);
}
```

### 3.2 Spaziature uniformi (non negoziabili)

- `body`: `font: 16px/1.65 var(--font)`, `overflow-x: hidden`.
- Contenitore: `.wrap { max-width: var(--max); margin: 0 auto; padding: 0 24px; }`.
- Sezioni: `section { padding: 52px 0; }` — uniforme in tutto il sito.
- Hero: `padding: 80px 0 56px` (desktop), griglia `1.1fr .9fr`, gap 48px.
- Griglie: `.grid { gap: 16px }`, colonne `g2/g3` → 2 col ≤960px → 1 col ≤600px.
- Card: `padding: 22px`, radius `var(--radius)`, hover `translateY(-2px)`.
- Testi sezione: `h2` grande, `.section-lead` max 780px, colore `--text-dim`.

### 3.3 Titoli con accento (identità visiva)

L'`h1` del hero usa gradiente testo; sulle sottopagine le span `.it/.en` del titolo
ereditano lo stesso gradiente ambra→teal:

```css
.hero h1 { background: linear-gradient(135deg, var(--text), var(--text-2));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.hero h1 .accent,
.hero h1 .it, .hero h1 .en {
  background: linear-gradient(135deg, var(--accent), var(--teal));
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
}
```

### 3.4 Tema chiaro/scuro

- `theme-init.js` (sincrono nel `<head>`, prima del CSS): legge `localStorage` con prefisso
  del sito, fallback `prefers-color-scheme`, imposta `data-theme` su `<html>` e aggiunge `class="js"`.
- Tutto il CSS usa solo token: nessun colore fisso fuori da `:root`/`[data-theme="light"]`.
- Storage: `localStorage` con prefisso **unico per sito** (`<nome>_theme`, `<nome>_lang`) —
  l'host serve più siti e il prefisso evita collisioni.

---

## 4. Doppia lingua (IT/EN)

### 4.1 Contenuto di pagina: coppie di span

Ogni testo visibile porta la coppia IT/EN; il CSS mostra solo la lingua corrente:

```html
<p><span class="it">Testo italiano.</span><span class="en">English text.</span></p>
```

```css
html[lang="en"] .it { display: none !important; }
html[lang="it"] .en { display: none !important; }
```

- `<html lang="it">` nel sorgente: l'italiano è la lingua base, visibile anche senza JS.
- La span `.it`/`.en` è ammessa ovunque: paragrafi, titoli, chip, figcaption, bottoni tab.

### 4.2 Chrome (nav, titoli, footer): dizionario

`assets/i18n.js` esporta `DICT = { it: {...}, en: {...} }` con chiavi punteggiate
(`nav.home`, `stampa.title`, `footer.built`). In pagina:

- testo: `data-i18n="chiave"`;
- `<title>`: `data-i18n-title="chiave"`;
- meta description: `data-i18n-description="chiave"`;
- attributi: `data-i18n-attr="aria-label:chiave;title:chiave"`.

`site.js.applyLang()` sostituisce i testi, imposta `<html lang>`, sincronizza OG/Twitter,
salva la scelta in `localStorage` (prefisso sito) ed emette l'evento `<prefisso>:languagechange`.

### 4.3 Regole

- Mai testo italiano senza la sua span inglese (e viceversa).
- Le chiavi DICT si aggiungono in ENTRAMBE le lingue, sempre.
- Caption sotto le immagini: descrizione coerente del contenuto, in doppia lingua
  (mai meta-testi tipo "Sticker: ..." o "Screenshot di ...").

---

## 5. Nav (header) — desktop e mobile

### 5.1 Markup

```html
<a class="skip-link" href="#main-content" data-i18n="nav.skip">Vai al contenuto</a>
<header class="top" id="site-header">
  <nav class="nav wrap" aria-label="Navigazione principale" data-i18n-attr="aria-label:nav.label">
    <a href="index.html" class="brand" aria-label="nome — home">
      <span class="brand-mark" aria-hidden="true"><span class="dot"></span></span>
      <span class="brand-name">nome<span class="accent">sito</span></span>
    </a>
    <button id="menuToggle" class="menu-toggle" type="button"
            aria-controls="navLinks" aria-expanded="false"
            aria-label="Apri il menu" hidden>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
      <span class="menu-label">Menu</span>
    </button>
    <div id="navLinks" class="nav-links">
      <a href="index.html" class="nav-link active" aria-current="page" data-i18n="nav.home">Home</a>
      <!-- una voce per pagina, stesso ordine in tutto il sito -->
      <a href="https://github.com/utente" class="nav-link" target="_blank" rel="noopener noreferrer">GitHub</a>
    </div>
    <div class="nav-actions">
      <button id="langBtn" class="ctrl-btn lang-btn" type="button" hidden>…</button>
      <button id="themeBtn" class="ctrl-btn theme-btn" type="button" hidden>…</button>
    </div>
  </nav>
</header>
```

### 5.2 Menu mobile — best practice (obbligatorie)

Il solo hamburger NON basta: l'utente deve capire al volo che c'è un menu.

1. **Bottone etichettato nel markup iniziale**: icona + testo "Menu" scritti direttamente
   nell'HTML, visibili al primo sguardo — MAI iniettati dal JS dopo il primo tap.
2. **Target tattile**: area minima 44×44px (`min-width/min-height: 44px`).
3. **Evidenza colore**: bordo e testo nel colore accento, hover con glow —
   stesso linguaggio dei tab: si VEDE che è cliccabile.
4. **Stati ARIA**: `aria-expanded` aggiornato, `aria-controls="navLinks"`,
   `aria-label` Apri/Chiudi via DICT.
5. **Chiusura multipla**: click sul link, tasto `Esc`, click fuori dall'header,
   resize a desktop.
6. **Gestione focus**: all'apertura focus sul primo link (`preventScroll`),
   alla chiusura ritorno al bottone; `:focus-visible` visibile su bottoni e link.
7. **Pannello leggibile**: full-width sotto l'header, sfondo `--bg`, ombra,
   link con padding ≥13px e font ≥14.5px (target ≥44px), griglia 2 colonne
   (1 colonna ≤560px).
8. **No-JS**: senza JavaScript il pannello non collassa — i link restano visibili
   e raggiungibili sotto l'header (`html:not(.js) .nav-links`).

### 5.3 Comportamento JS (site.js)

- `setMenu(open)`: toggle `.open`, `aria-expanded`, e **swap solo del path SVG** dell'icona
  (`hamburger` ↔ `X`). Mai `innerHTML` rebuild: il bottone e l'etichetta restano stabili.
- **Focus**: nessun focus forzato al primo link in apertura (su touch dà la sensazione che
  il menu non risponda). Alla chiusura via bottone o `Esc` il focus torna sul bottone.
- `Esc` e click fuori dall'header: chiusura globale. Click su link: chiusura.
- Desktop ≥981px: menu inline, bottone nascosto.

---

## 6. Componenti di pagina

### 6.1 Hero

```html
<section class="hero wrap reveal">
  <div>
    <h1><span class="it">Titolo</span><span class="en">Title</span></h1>
    <p class="lead">
      <span class="it">Sottotitolo italiano.</span>
      <span class="en">English subtitle.</span>
    </p>
    <div class="cta">
      <a class="btn primary" href="…">…</a>
      <a class="btn ghost" href="…">…</a>
    </div>
    <div class="badges">
      <span class="badge"><b>Parola</b> chiave</span>
    </div>
  </div>
  <div class="hero-face-wrap reveal" style="transition-delay:.15s">
    <div class="hero-face-frame">
      <img src="assets/img/…jpg" alt="descrizione" style="display:block;width:100%;border-radius:16px">
    </div>
  </div>
</section>
```

### 6.2 Section head (ogni sezione)

```html
<section id="id-sezione" class="wrap">
  <div class="section-head reveal">
    <div><h2><span class="it">Titolo</span><span class="en">Title</span></h2></div>
    <p class="section-lead">
      <span class="it">Descrizione sezione.</span>
      <span class="en">Section description.</span>
    </p>
  </div>
  <!-- contenuto -->
</section>
```

### 6.3 Card (formato standard)

```html
<article class="card">
  <h3><span class="it">Titolo</span><span class="en">Title</span></h3>
  <p><span class="it">Descrizione completa (2-4 frasi).</span>
     <span class="en">Full description (2-4 sentences).</span></p>
  <div class="chips"><span class="chip">Tecnologia</span><span class="chip">Tag</span></div>
  <div class="shot" style="margin-top:14px">
    <img src="assets/img/nome-tema.jpg" alt="Descrizione dell'immagine">
    <figcaption><span class="it">Trafiletto descrittivo IT.</span><span class="en">Descriptive EN caption.</span></figcaption>
  </div>
  <div class="cta" style="margin-top:14px">
    <a class="btn primary sm" href="…">Azione</a>
  </div>
</article>
```

Ordine interno fisso: **h3 → p → chips → shot → cta**. L'immagine (`shot`) è opzionale.

### 6.4 Immagini in card: formato fisso

```css
.card .shot img { aspect-ratio: 4 / 3; object-fit: cover; object-position: center; max-height: 340px; }
```

Tutte le immagini in card hanno lo stesso frame 4:3 → griglie sempre allineate.

### 6.5 Gallerie (fuori card)

```html
<div class="gallery reveal-stagger">
  <figure class="shot">
    <img src="assets/img/…jpg" alt="…">
    <figcaption><span class="it">…</span><span class="en">…</span></figcaption>
  </figure>
</div>
```

`.gallery` 3 colonne (2 ≤860px, 1 ≤560px). Le immagini ingrandiscono con la lightbox.

### 6.6 Tab / sottotab (aree multiple in una pagina)

```html
<div class="tabs" data-tabs>
  <div class="tab-bar" role="tablist" aria-label="…">
    <button class="tab-btn" role="tab" aria-selected="false" aria-controls="tab-a"
            id="tabbtn-a" type="button" data-tab="a">
      <span class="it">Tab A</span><span class="en">Tab A</span>
    </button>
    <!-- … -->
  </div>
  <div class="tab-panel" role="tabpanel" id="tab-a" aria-labelledby="tabbtn-a" data-tab="a">
    <p class="section-lead">…</p>
    <div class="grid g2 reveal-stagger">…card…</div>
  </div>
</div>
```

CSS (evidenza cliclabile, linguaggio accento):

```css
.tab-btn { border: 1px solid var(--accent-soft); background: var(--surface); color: var(--accent);
  border-radius: 999px; padding: 8px 16px; font-weight: 600; cursor: pointer; }
.tab-btn:hover { background: var(--accent-soft); box-shadow: 0 0 14px var(--accent-glow); }
.tab-btn.active { background: linear-gradient(135deg, var(--accent), var(--accent-dim));
  color: var(--accent-ink); border-color: var(--accent); }
html.js .tab-panel { display: none; }
html.js .tab-panel.active { display: block; }
```

JS `initTabs()`: click → pannello attivo, frecce ←→ per muoversi, `aria-selected` aggiornato.
**No-JS**: tutti i pannelli restano visibili in sequenza.

### 6.7 Altri componenti

- **Stats**: `.stats-row` + `.stat` con `data-stat`/`data-count` (contatore animato al viewport).
- **Panel**: `.panel` + `.panel-b` per box importanti (flussi, note).
- **Link card**: `.link-grid` + `.link-card` per contatti/link esterni.
- **Footer**: nome + nota (statico/analytics) + link sorgente + licenza.
- **404**: hero ridotto + bottoni Home/Progetti; sempre presente.

---

## 7. JS condiviso (assets/site.js)

Un solo modulo ES per tutto il sito; init in questo ordine:

```js
function init() {
  initTabs();      // tab/sottotab
  initNav();       // menu mobile, lingua, tema
  initCounters();  // contatori data-stat
  initReveals();   // animazioni al scroll (rispetta prefers-reduced-motion)
  initLightbox();  // gallerie ingrandibili (focus trap, Esc, frecce)
  applyLang();
  applyTheme();
}
```

Eventi custom: `<prefisso>:languagechange`, `<prefisso>:themechange`.
Espone `window.NomeSite = { language, theme, page, toggleLanguage, toggleTheme }`.

---

## 8. Immagini — pipeline standard

1. **Nomi**: contenuto-based, ASCII, minuscoli con trattini: `sticker-networking-router.jpg`.
2. **Dimensione**: lato massimo **800px** (copertura retina per card ~370px), JPEG **qualità 80**.
3. **Uniformità**: l'immagine ha un formato dominante; nelle card il CSS impone frame 4:3
   (`object-fit: cover`) → griglia sempre allineata.
4. **Alt**: descrizione del contenuto, mai "Sticker: …" / "Screenshot di …".
5. **Caption (figcaption)**: testo descrittivo bilingue, aggiunge informazione, non ripete il card.
6. **Peso**: ogni immagine ≤ ~120KB. Tool: System.Drawing/PowerShell (resize + q80) o equivalenti.
7. Le immagini si ingrandiscono con la lightbox: niente link wrapper attorno.

---

## 9. SEO

Nel `<head>` di **ogni pagina**, in quest'ordine:

```html
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title data-i18n-title="pagina.title">Titolo — Sito</title>
<meta name="description" data-i18n-description="pagina.meta" content="…">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="canonical" href="https://utente.github.io/pagina.html">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Nome Sito">
<meta property="og:locale" content="it_IT">
<meta property="og:locale:alternate" content="en_US">
<meta property="og:title" content="…">
<meta property="og:description" content="…">
<meta property="og:url" content="…">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="…">
<meta name="twitter:description" content="…">
```

- Home: aggiungere JSON-LD `Person`/`Organization` con `sameAs` (GitHub, altri profili).
- **sitemap.xml**: un `<url>` per ogni pagina, con `lastmod` (data del rilascio) e priorità
  (home 1.0, pagine principali 0.8, secondarie 0.6). Aggiornare a ogni nuova pagina.
- **robots.txt**: `Allow: /` + riga `Sitemap:`.

---

## 10. Tracking — GTM + GA4

### 10.1 Snippet (tutte le pagine)

Nel `<head>`, **dopo** `theme-init.js` e **prima** del CSS:

```html
<!-- Google Tag Manager (GTM-XXXXXXXXXX) + Analytics 4 (G-XXXXXXXXXX) -->
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-XXXXXXXXXX"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
</script>
```

### 10.2 Regole

- **Un solo** container GTM per sito. Mai GTM + gtag.js con lo stesso ID: doppio conteggio.
- `async` sempre. Snippet in **ogni pagina**. ID solo in `site.config.json`.
- GA4 (`G-…`) si configura **dentro GTM** (tag GA4, trigger All pages), non via doppio snippet.
- Footer del sito dichiara la presenza di analytics (IT/EN), es.:
  "Sito statico bilingue. Analytics GA4/GTM con IP anonimizzato."
- Variante GDPR (siti UE con banner consenso): non caricare GTM prima del consenso;
  loader consent-gated in `assets/analytics.js`. Richiesta esplicita del committente.

---

## 11. Accessibilità (checklist fissa)

- Skip-link al contenuto. `lang` corretto su `<html>`, aggiornato allo switch lingua.
- Alt descrittivi su ogni immagine. Caption bilingui.
- Contrast AA (testo `--text` su `--bg`, accento usato per elementi interattivi).
- Focus visibile (`:focus-visible` outline accento) su link, bottoni, tab.
- Tab con ruoli ARIA (`tablist/tab/tabpanel`, `aria-selected`, `aria-controls`)
  e navigazione frecce. Menu mobile con Esc, click fuori, focus management.
- Animazioni off con `prefers-reduced-motion`. Lightbox: focus trap, `Esc`, frecce.

---

## 12. Loop di verifica (prima di ogni commit)

1. Server locale: `python -m http.server 8765 --directory .` (moduli ES non girano su `file://`).
2. Browser su ogni pagina toccata:
   - console **senza errori**;
   - tutte le `main img` caricate (`naturalWidth > 0`);
   - switch lingua IT/EN funziona e persiste;
   - switch tema funziona e persiste (pagine successive rispettano la scelta);
   - menu mobile: bottone visibile ed etichettato, apertura/chiusura (link, Esc, click fuori);
   - tab: click e frecce cambiano pannello;
   - lightbox: apre, naviga, chiude.
3. Check statici: bilanciamento tag HTML, `node --check` su ogni JS, nessun `&` nudo nel testo.
4. Git: commit per area tematica, messaggi convenzionali (`feat:`, `fix:`, `chore:`, `docs:`).
5. Push → GitHub Pages (branch `main`, radice `/`) → verifica HTTP 200 su pagine e asset toccati.

---

## 13. Quick start (nuovo sito in 10 passi)

1. Crea repo `utente.github.io` o `progetto` → attiva Pages (main, radice).
2. Copia `SITE_STANDARD.md` nella repo.
3. Crea struttura §2 + `site.config.json` (§2.1).
4. Copia il design system (token §3 + componenti §6) da un sito conforme.
5. Scrivi le pagine: nav (§5) + hero (§6.1) + sezioni (§6.2) + card (§6.3).
6. Se serve una pagina a più aree: tab (§6.6).
7. Prepara immagini (§8). Imposta SEO (§9).
8. Aggiungi tracking (§10) e `site.config.json` con gli ID reali.
9. Se è un **sito di progetto**: link al sito generale in nav e footer (§0).
10. Loop di verifica (§12) → commit → push → verifica live.

---

*Fine dello standard. Ogni progetto che segue questo file produce siti coerenti tra loro:
stesso layout, stessi componenti, stessa qualità — indipendentemente da chi li crea.*
