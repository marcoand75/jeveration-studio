# Profilo del sito

Standard adottato: 2.0.0 · Livello obiettivo: 2 · Ultima revisione: 2026-12-03

## Scheda progetto

| Campo | Valore |
|---|---|
| Nome | Jeveration Studio |
| Account e repository | `marcoand75`, `jeveration-studio` (privata) |
| Definizione (IT) | Jeveration Studio è un gestore locale per il modello text-to-image Jeveration già addestrato: interfaccia Studio, launcher di setup con controllo dei requisiti e API REST, con motore GGUF su Windows. |
| Definizione (EN) | Jeveration Studio is a local manager for the pre-trained Jeveration text-to-image model: Studio UI, Setup launcher with requirements checklist, and REST API, with the GGUF engine on Windows. |
| Tipo | Applicazione locale (interfaccia + API) costruita attorno a un modello di diffusione |
| Pubblico e azione principale | Chi ha il modello Jeveration già addestrato e vuole generare immagini in locale; azione: seguire l'avvio rapido e aprire la Studio UI |
| Lingue | `it` (predefinita), `en` |
| URL | `https://marcoand75.github.io/jeveration-studio/` (sito di progetto) |
| Sito esistente | No, sito nuovo (nessun URL pubblico precedente) |
| Licenza | PolyForm Noncommercial 1.0.0 — <https://polyformproject.org/licenses/noncommercial/1.0.0> (codice dello Studio); le terze parti mantengono le loro licenze (vedi THIRD_PARTY_LICENSES.md) |
| Marchio | Accento `--accent` del tema; favicon SVG generata; immagine sociale 1200×630 generata |
| Natura commerciale | Gratuito, uso non commerciale; nessuna transazione sul sito |
| Analytics e terze parti | Nessuno, nessun cookie non tecnico, nessun contenuto incorporato |
| Crawler AI | Consentiti sia ricerca sia addestramento (nessuna regola di blocco); progetto non riservato |
| Prove disponibili | Screenshot della Studio UI, generazioni reali del modello GGUF, tempi misurati sulla RTX 4060 Laptop (riportati con data e metodo) |

## Pagine e intenti

| URL | Lingua | Domanda dell'utente | Azione |
|---|---|---|---|
| `/` | it | Che cos'è e fa al caso mio? | Provare (avvio rapido) |
| `/en/` | en | Same, in English | Installare |

## Crawler AI

Scelta: nessun blocco, `robots.txt` non presente nella sottocartella del progetto (§2.1: verrebbe ignorato; è ammesso tutto per impostazione predefinita). Data: 2026-12-03. Motivazione: progetto personale non commerciale, nessun contenuto da proteggere.

## Terze parti e privacy

| Servizio | Scopo | Dati | Consenso necessario |
|---|---|---|---|
| Nessuno | — | — | — |

Hosting: GitHub Pages (dati tecnici dei visitatori trattati da GitHub come host).

## Deroghe

Nessuna. Tutte le regole del livello 2 applicabili a un sito di progetto sono rispettate; il controllo automatico gira senza errori.

## Note

- Il deploy da repository privata richiede un piano GitHub che includa GitHub Pages per repository privati (Pro/Team); in caso contrario il workflow `Site` resta pronto ma il deploy non parte. Il repository resta **privato** finché non viene deciso diversamente.
- I placeholder `[HOLDER NAME]` di `LICENSE.md` sono ancora da sostituire (nome del titolare dei diritti).