# Site Profile — Jeveration Studio

- **Project**: Jeveration Studio (`v1.0.0`)
- **Section**: AI & Local Generative Modeling (`data-section="ai"`)
- **Palette**: Amber `#ffa940` (`#c2410c` Light) & Teal `#37d4a0` (`#0d9488` Light)
- **Repository**: `https://github.com/marcoand75/jeveration-studio`
- **Canonical Site URL**: `https://marcoand75.github.io/jeveration-studio/`
- **Author Hub**: `https://marcoand75.github.io/` (Marco Andreacchio, `@marcoand75`)
- **Site Directory**: `docs/site/` (configured in `site.config.json` and `.github/workflows/pages.yml`)
- **Analytics**: GTM `GTM-WBH5H325` · GA4 `G-Q7WG7KLZ7C` (`assets/site.js` / `<head>`)
- **Languages**: Italian (`it`) & English (`en`) via `assets/i18n.js`
- **Themes**: Dark & Light via `assets/theme-init.js` + `assets/site.js`
- **Pages**:
  1. `index.html` — Overview, Architecture, Benchmarks, Features, Live UI Preview
  2. `download.html` — Release Downloads, Packages (`exe.zip`, `portable.zip`, `setup.exe`, `linux.tar.gz`), GitHub Release API integration
  3. `architecture.html` — System-One Pipeline, GGUF vs PyTorch Hybrid Bridge, Memory Budget
  4. `models.html` — Model Matrix (`Jeveration`, `Qwen3.5-4B`, `TA-TiTok`, `CLIP`), Tasks & VRAM
  5. `install.html` — Windows / Linux Setup, CUDA + MSVC Helper Build, Source Run
  6. `api.html` — FastAPI REST & WebSocket Reference (`/v1/*`, `/ws/events`, Swagger `/docs`)
  7. `docs.html` — Documentation Index, Governance, Licenses & Citations
  8. `404.html` — Branded Not Found fallback (`noindex`)
- **Verification**:
  - `python tools/update_stats.py`
  - `python tools/check_site.py`
