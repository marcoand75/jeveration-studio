# Architecture & Design Decisions

## ADR-001: Replace Monolingual Gradio Prototypes with FastAPI + Vanilla Cyber-Editorial Web UI
- **Context**: Prior `app_ui.py` (Italian-only Gradio) and `setup_ui.py` (English-only Gradio) duplicated layout logic, pulled large frontend runtime overhead, lacked bilingual toggle, light theme, live telemetry sparklines, simplified settings, and updater integration.
- **Decision**: Serve the unified Dual-Theme (`dark`/`light`) & Bilingual (`it`/`en`) Web UI directly from `api.py` (`ui/web/`), retaining `app_ui.py` and `setup_ui.py` as thin launcher entry points via `ui/desktop.py`.
- **Consequences**: Single backend port (`8077`), zero Node/npm build tooling required in `ui/web/`, instant startup, REST + WebSocket parity, and clean `pywebview` native desktop embedding.

## ADR-002: Lightweight `JeverationStudio.exe` (~30 MB) + External `.venv` Delegation
- **Context**: Bundling `torch==2.7.1+cu128` inside PyInstaller produces a >3 GB archive, exceeding GitHub Releases' 2 GB asset cap and bloating every release update.
- **Decision**: PyInstaller compiles a self-contained ~30 MB launcher/FastAPI shell excluding `torch`, `transformers`, `open_clip`, and `weights/`. When `ROOT/.venv` exists on disk, `ui/desktop.py` delegates backend execution to `.venv` under a Windows Job Object; on clean systems without `.venv`, the frozen executable starts FastAPI directly using lazy `torch` imports (`_require_torch()`) on `/?tab=setup`.
- **Consequences**: Fast downloads, reliable first-run setup UI on virgin Windows PCs, and full CUDA acceleration once `.venv` is initialized.

## ADR-003: Single `studio.toml` with Comment-Preserving `tomlkit` Updates
- **Context**: Users edit comments and custom paths in `studio.toml`. Re-serializing with standard writers strips comments.
- **Decision**: Use `tomlkit` with schema validation and atomic `.toml.tmp` -> `os.replace()` swaps in `ui/config.py`.
- **Consequences**: UI Settings forms and Raw TOML edits share one deterministic source of truth.

## ADR-004: Amber (`#ffa940`) + Teal (`#37d4a0`) Visual Identity for AI Generative Section
- **Context**: Multi-project portfolio ecosystem aligns palette by category (`data-section="ai"`).
- **Decision**: Use Amber + Teal accents across both the Studio UI (`ui/web/design-system.css`) and multi-page documentation site (`docs/site/assets/style.css`), with matching geometric SVG icon (`icon.svg` / `favicon.svg` / `icon.ico`).
