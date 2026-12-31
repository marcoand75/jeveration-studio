# Site Template & Maintenance Guide (`docs/site/`)

`docs/site/` follows **SITE_STANDARD.md v2.1** for portfolio consistency across `marcoand75.github.io` projects.

## Directory Layout

```text
docs/site/
├── SITE_STANDARD.md       # Authoritative standard specification (v2.1)
├── site.config.json       # Site URL, repo slug, GTM/GA4 IDs
├── index.html             # Main landing page
├── download.html          # Executables, portable archives & SHA256 verification
├── architecture.html      # System-One & GGUF C++ IPC technical architecture
├── models.html            # Weights, GGUF quantizations, VRAM & task matrix
├── install.html           # Windows & Linux installation & llama.cpp build guide
├── api.html               # REST JSON/multipart & WebSocket API guide
├── docs.html              # Documentation hub, licenses & arXiv citations
├── 404.html               # Custom 404 fallback page (noindex)
├── sitemap.xml            # Must match every indexable .html page exactly
├── robots.txt
├── llms.txt               # Structured AI/LLM crawler index
└── assets/
    ├── style.css          # Unified Cyber-Editorial dual-theme CSS (data-section="ai")
    ├── site.js            # Navigation dropdowns, theme switch, code copy, GitHub release loader
    ├── i18n.js            # IT/EN bilingual switcher
    ├── theme-init.js      # Zero-FOUC early theme & lang attribute initialization
    ├── favicon.svg        # Amber/Teal JS vector icon
    ├── og-cover.png       # 1200x630 OpenGraph / Twitter card banner
    └── img/               # Optimized WebP/PNG screenshots & visual outputs (<= 150 KB each)
```

## Updating Content & Publishing

1. Refresh computed source statistics in site pages (if supported):
   ```bash
   python tools/update_stats.py
   ```
2. Validate HTML, `<title>`, meta descriptions, `og:*`/`twitter:*` cards, canonical URLs, `width`/`height`/`alt` on `<img>`, internal links, and `sitemap.xml` completeness:
   ```bash
   python tools/check_site.py
   ```
3. Push to `main`: `.github/workflows/pages.yml` automatically validates `tools/check_site.py` and deploys `docs/site/` to GitHub Pages whenever repository variable `SITE_PUBLISH == 'true'`.
