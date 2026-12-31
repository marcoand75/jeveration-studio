<div align="center">
  <img src="ui/web/icon.svg" alt="Jeveration Studio" width="96" height="96" />
  <h1>Jeveration Studio</h1>
  <p><strong>Studio generativo locale System-One · Text-to-Image &amp; Dense Prediction in un solo passaggio</strong></p>
  <p>
    <a href="https://github.com/marcoand75/jeveration-studio/releases"><img src="https://img.shields.io/badge/release-v1.0.0-ffa940?style=flat-square" alt="Release v1.0.0" /></a>
    <a href="https://marcoand75.github.io/jeveration-studio/"><img src="https://img.shields.io/badge/docs-sito%20progetto-37d4a0?style=flat-square" alt="Sito progetto" /></a>
    <a href="LICENSE.md"><img src="https://img.shields.io/badge/licenza-PolyForm%20NC%201.0.0-64748b?style=flat-square" alt="Licenza" /></a>
    <img src="https://img.shields.io/badge/piattaforma-Windows%20%7C%20Linux-38bdf8?style=flat-square" alt="Piattaforma" />
  </p>
  <p>
    <a href="README.md">English</a> · <strong>Italiano</strong> ·
    <a href="https://marcoand75.github.io/jeveration-studio/">Sito progetto</a> ·
    <a href="https://github.com/marcoand75/jeveration-studio/releases">Download</a> ·
    <a href="https://marcoand75.github.io/">Sito autore</a>
  </p>
</div>

---

**Jeveration Studio** è un'applicazione desktop e API REST locale per **Jeveration** (*"Jeveration: One-Pass System-One Generative Modeling"*, [arXiv:2611.24738](https://arxiv.org/abs/2611.24738)). Esegue in locale sintesi **Text-to-Image 512×512 in un singolo passaggio** e **Dense Prediction** per interni (segmentazione 13 classi NYUv2, profondità metrica, normali di superficie), anche su GPU Windows da **8 GB VRAM** grazie al ponte GGUF `Q4_K_M` (`llama.cpp`).

## Caratteristiche principali

- **Interfaccia Desktop & Web Dual-Theme / Bilingue**: UI Cyber-Editorial **Scuro / Chiaro** e **IT / EN** servita direttamente da FastAPI (`api.py`), con finestra nativa `pywebview`, splash screen, System Tray Windows (`tools/tray.ps1`) e avvio silenzioso `JeverationStudio.vbs`.
- **Due motori di inferenza**:
  - **GGUF (`Q4_K_M`, predefinito)**: Funziona su Windows e Linux tramite `gguf_src/tools/jev-backbone.exe` (`llama.cpp` + CUDA/CPU) — ideale per GPU da 8 GB VRAM (~4,3s per immagine 512×512 su RTX 4060 Laptop).
  - **PyTorch (`BF16`)**: Pipeline completa di riferimento (`jeveration/pipeline.py`) per Linux/WSL2 con Triton + `flash-linear-attention`, che abilita anche 6 task Image-to-Image (`hed`, `depth`, `colorize`, `anime`, `ghibli`, `watercolor`).
- **Telemetria live e Galleria**: Sparkline WebSocket (`/ws/events`) per VRAM, RAM e CPU; galleria filtrabile e ricercabile con lightbox, riuso prompt/seed e conferma di sicurezza per lo svuotamento.
- **Impostazioni semplificate & Selettore cartelle**: Configura `studio.toml` da form guidato con selettore cartelle (`/v1/fs/browse`), salvataggio atomico `tomlkit` (preserva i commenti) ed editor TOML grezzo opzionale.
- **Aggiornamenti via GitHub Releases**: Controlla nuove versioni su `marcoand75/jeveration-studio`, valida URL HTTPS e archivi (protezione Zip-Slip), esegue il backup di `studio.toml` e preserva `weights/`, `models/`, `gallery/` e `.venv/`.

## Screenshot

| Studio — Tema Scuro (IT) | Studio — Tema Chiaro (EN) |
|---|---|
| ![Jeveration Studio Dark IT](docs/UI/screenshots/studio_dark_it.png) | ![Jeveration Studio Light EN](docs/UI/screenshots/studio_light_en.png) |

## Avvio rapido

### Windows (Eseguibile / Portable)
1. Scarica `Jeveration-Studio-1.0.0-win64-portable.zip` (oppure l'installer) da [GitHub Releases](https://github.com/marcoand75/jeveration-studio/releases).
2. Estrai e avvia `JeverationStudio.exe` (oppure `start.bat` o `JeverationStudio.vbs`).
3. Su un PC nuovo, esegui i passaggi **1 → 4** in **Motore & Setup** per creare `.venv`, installare PyTorch CUDA, scaricare i modelli e compilare `jev-backbone.exe`.

### Da sorgenti
```powershell
git clone https://github.com/marcoand75/jeveration-studio.git
cd jeveration-studio
.\setup.ps1      # Windows (oppure ./setup.sh su Linux/WSL)
.\start.bat      # Windows (oppure ./start.sh su Linux/WSL)
```

## Autore, Licenza e Crediti

- **Autore**: **Marco Andreacchio** (`@marcoand75`) · [marcoand75.github.io](https://marcoand75.github.io/) · [GitHub](https://github.com/marcoand75)
- **Licenza**: **PolyForm Noncommercial License 1.0.0** ([LICENSE.md](LICENSE.md)) — uso non commerciale.
- **Licenze di terze parti**: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) · [NOTICE](NOTICE)
- **Crediti scientifici**: `Carol-lyh/Jeveration` (`arXiv:2611.24738`), `Meshwa/Jeveration-GGUF`, `Qwen/Qwen3.5-4B` (Apache 2.0), `bytedance/TA-TiTok` (Apache 2.0), `openai/clip-vit-large-patch14` (MIT), `ggml-org/llama.cpp` (MIT).
