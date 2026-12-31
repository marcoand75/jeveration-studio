# Security Policy

## Supported Versions

Security fixes are released for the latest `1.x` release of **Jeveration Studio** on `main` and via [GitHub Releases](https://github.com/marcoand75/jeveration-studio/releases).

## Built-in Security Safeguards

- **Local-only default binding**: FastAPI (`api.py`) binds to `127.0.0.1:8077` by default (`studio.toml`), preventing unintended LAN/public exposure unless explicitly configured by the user.
- **Trusted GitHub Update Origin**: The built-in updater (`ui/updater.py`) restricts downloads exclusively to official HTTPS `marcoand75/jeveration-studio` release/codeload/GitHub-asset URLs, verifies archive member paths against path traversal (Zip-Slip / Tar symlink escape), and preserves `studio.toml` + user directories.
- **Destructive Action Guards**: `DELETE /v1/gallery` rejects unconfirmed full wipes (`confirm=true` or explicit `kind=` required), and raw TOML edits are schema-validated before atomic replacement.

## Reporting a Vulnerability

If you discover a security vulnerability in Jeveration Studio (such as archive extraction traversal, command injection in setup scripts, or unsafe deserialization):

1. **Do not open a public GitHub issue** with exploit details.
2. Report privately via [GitHub Security Advisories](https://github.com/marcoand75/jeveration-studio/security/advisories/new) or contact `@marcoand75` via [marcoand75.github.io](https://marcoand75.github.io/).
3. Include affected files, reproduction steps, and impact assessment.

Reports are acknowledged within 72 hours.
