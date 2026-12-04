# Profilo del sito

Standard adottato: 2.0.0 · Livello obiettivo: 2 · Ultima revisione: 2026-12-04

## Scheda progetto

| Campo | Valore |
|---|---|
| Nome | Jeveration Studio |
| Autore | Marco Andreacchio — [marcoand75](https://github.com/marcoand75) |
| Account e repository | `marcoand75`, `jeveration-studio` (privata) |
| Definizione (IT) | Jeveration Studio è un gestore locale per il modello text-to-image Jeveration già addestrato: interfaccia Studio, launcher di setup con controllo dei requisiti e API REST, con motore GGUF su Windows. |
| Definizione (EN) | Jeveration Studio is a local manager for the pre-trained Jeveration text-to-image model: Studio UI, Setup launcher with requirements checklist and REST API, GGUF engine on Windows. |
| Tipo | Applicazione locale (interfaccia + API) costruita attorno a un modello di diffusione |
| Pubblico e azione principale | Chi ha il modello Jeveration già addestrato e vuole generare immagini in locale; azione: seguire l'avvio rapido e aprire la Studio UI |
| Lingue | `it` e `en` sullo stesso URL con commutatore (allineato agli altri siti dell'autore) |
| URL | `https://marcoand75.github.io/jeveration-studio/` |
| Repository | https://github.com/marcoand75/jeveration-studio (privata) |
| Sito esistente | No, sito nuovo (nessun URL pubblico precedente) |
| Licenza | PolyForm Noncommercial 1.0.0 — <https://polyformproject.org/licenses/noncommercial/1.0.0> (codice dello Studio); le terze parti mantengono le loro licenze (vedi THIRD_PARTY_LICENSES.md) |
| Marchio | Design system v3 allineato agli altri siti `marcoand75` (accento ciano #35e0ff, tema scuro/chiaro, reveal, lightbox), favicon SVG generata, immagine sociale 1200×630 generata |
| Natura commerciale | Gratuito, uso non commerciale; nessuna transazione sul sito |
| Analytics e terze parti | Google Tag Manager (container `GTM-WBH5H325`) + Analytics 4 (`G-Q7WG7KLZ7C`) attivi solo dopo consenso esplicito; nessun cookie prima del consenso. Nessun altro servizio, nessun contenuto incorporato. |
| Crawler AI | Consentiti sia ricerca sia addestramento (nessuna regola di blocco); progetto non riservato |
| Prove disponibili | Screenshot della Studio UI reale, generazioni reali del modello GGUF, tempi misurati sulla RTX 4060 Laptop (riportati con data e metodo) |

## Pagine e intenti

| URL | Lingua | Domanda dell'utente | Azione |
|---|---|---|---|
| `/` | it/en (toggle) | Che cos'è e fa al caso mio? | Provare (avvio rapido) |

## Deroghe

- **D-001 — Lingue sullo stesso URL con commutatore** (§5.2). Motivazione: coerenza con l'ecosistema di siti dell'autore, tutti con un unico URL per pagina e commutatore IT/EN (es. [Sparky-ESP32](https://marcoand75.github.io/Sparky-ESP32/)). Nessun reindirizzamento automatico per lingua: la scelta è esplicita e resta nel browser. Conformità: un solo URL indicizzabile, un solo `<h1>`, canonical unico, `lang` aggiornato dal commutatore; hreflang e sitemap multilingua non servono.
- **D-002 — Google Tag Manager / Analytics 4** (§2.1, deroga al divieto di terze parti). Motivazione: l'autore vuole misurare l'uso del sito. Mitigazioni: caricamento **async** (non blocca il rendering, `check_site.py` non segnala script bloccanti), **nessun cookie prima del consenso**, banner di consenso con scelta salvata in `localStorage`, `anonymize_ip` attivo, `allow_google_signals` disattivato. Il tracker resta **spento** finché gli ID nei meta `jeveration-gtm` / `jeveration-ga4` sono placeholder (`GTM-XXXXXXXXXX` / `G-XXXXXXXXXX`) o vuoti.

## Crawler AI

Scelta: nessun blocco, `robots.txt` non presente nella sottocartella del progetto (§2.1: verrebbe ignorato; è ammesso tutto per impostazione predefinita). Data: 2026-12-04. Motivazione: progetto personale non commerciale, nessun contenuto da proteggere.

## Terze parti e privacy

| Servizio | Scopo | Dati | Consenso necessario |
|---|---|---|---|
| Google Tag Manager (`GTM-WBH5H325`) | Statistiche d'uso del sito (può includere GA4) | ID visita anonimo, pagine viste, provenienza (IP anonimizzato) | Sì (banner; nessun cookie prima) |

Hosting: GitHub Pages (dati tecnici dei visitatori trattati da GitHub come host).

## Riferimenti al modello (da verificare al controllo annuale)

- Carta: Jeveration: System One Models Now Generate — arXiv:2611.24738, Liu, Li, Zhang, Wang (2026).
- Pesi: [linlinlinlinsdada/Jeveration](https://huggingface.co/linlinlinlinsdada/Jeveration) — Apache-2.0.
- Conversione GGUF: [Meshwa/Jeveration-GGUF](https://huggingface.co/Meshwa/Jeveration-GGUF) — Apache-2.0 (Q4_K_M, 2,7 GB).
- Codice originale: [Carol-lyh/Jeveration](https://github.com/Carol-lyh/Jeveration) — Apache-2.0.

## Note

- **Deploy (verificato il 2026-12-04):** `gh api POST /repos/.../pages` restituisce HTTP 422 "Your current plan does not support GitHub Pages for this repository" — GitHub Pages non è disponibile per una repository privata sul piano Free. Il job `check` del workflow `Site` passa a ogni push; il job `deploy` è stato reso **manuale** (`workflow_dispatch`): parte solo con `gh workflow run Site` quando la repository diventa pubblica (o il piano include Pages per repo private). Anteprima locale: `python -m http.server 8765 --directory docs/site`.
- Placeholder del titolare dei diritti: sostituito con **Marco Andreacchio** in `LICENSE.md` il 2026-12-04.