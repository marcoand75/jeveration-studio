# Release Process

This checklist documents how **Jeveration Studio** releases are prepared, verified, tagged, and published to GitHub Releases and GitHub Pages.

## 1. Pre-Release Checklist

1. Ensure `VERSION`, `CHANGELOG.md`, `docs/RELEASE_NOTES/<VERSION>.md`, `packaging/`, and `docs/site/` agree on `<VERSION>`.
2. Run offline automated verification:
   ```bash
   python -m pytest tests -v
   python setup_ui.py --check
   python tools/check_site.py
   ```
3. Run at least one live GPU verification check (Text-to-Image + Dense Prediction) and confirm Web UI loads in both Dark & Light themes and IT & EN languages without browser console errors.
4. Refresh repository statistics in the static site if source files changed:
   ```bash
   python tools/update_stats.py
   ```

## 2. Build Local Release Artifacts

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\release.ps1 -SkipGitPush
```
Generated assets in `dist/`:
- `Jeveration-Studio-<VERSION>-win64-portable.zip`
- `Jeveration-Studio-<VERSION>-win64-exe.zip`
- `Jeveration-Studio-<VERSION>-win64-setup.exe` (when Inno Setup `ISCC.exe` is installed, or built by `.github/workflows/release.yml`)
- `SHA256SUMS.txt`

## 3. Tag & Publish via GitHub Actions

```bash
git add -A
git commit -m "chore(release): prepare v1.0.0"
git tag -a v1.0.0 -m "Jeveration Studio v1.0.0"
git push origin main --tags
```

Pushing `v*` triggers `.github/workflows/release.yml`, which builds Windows (Portable ZIP, Exe ZIP, Inno Setup Installer) + Linux (`tar.gz`), generates `SHA256SUMS.txt`, and publishes the GitHub Release using `docs/RELEASE_NOTES/<VERSION>.md`.
Pushing `main` updates `https://marcoand75.github.io/jeveration-studio/` automatically via `.github/workflows/pages.yml` (when repository variable `SITE_PUBLISH = true`).
