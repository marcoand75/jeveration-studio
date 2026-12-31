"""GitHub Releases update checker and safe self-updater for Jeveration Studio."""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import sys
import tarfile
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from . import paths as P

logger = logging.getLogger("jeveration.updater")

# Directories and user files never overwritten during in-place update
PRESERVE_DIRS = {
    "weights",
    "models",
    "gallery",
    "logs",
    "data",
    "runtime",
    ".venv",
    "venv",
    ".git",
    "third_party",
    "samples",
    "dense_out",
    "dist",
    "build",
    "wheels",
}
PRESERVE_FILES = {"studio.toml", "jev-backbone.log"}


def get_current_version() -> str:
    return P.get_version()


def parse_version(v: str) -> Tuple[int, ...]:
    clean = str(v or "").strip().lstrip("vV").split("-")[0].split("+")[0]
    parts: List[int] = []
    for p in clean.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def is_newer_version(latest: str, current: str) -> bool:
    return parse_version(latest) > parse_version(current)


def select_release_asset(assets: List[Dict[str, Any]], platform: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Pick the best release archive for the host OS (prefer portable ZIP on Windows, tar.gz on Linux)."""
    plat = platform or sys.platform
    candidates = assets or []
    if plat.startswith("win"):
        for a in candidates:
            name = str(a.get("name") or "").lower()
            if name.endswith(".zip") and "portable" in name and "wheels" not in name:
                return a
        for a in candidates:
            name = str(a.get("name") or "").lower()
            if name.endswith(".zip") and "linux" not in name and "wheels" not in name:
                return a
    elif plat.startswith("linux"):
        for a in candidates:
            name = str(a.get("name") or "").lower()
            if name.endswith("-linux.tar.gz") or name.endswith(".tar.gz"):
                return a
    return None


@dataclass
class UpdateProgress:
    status: str = "idle"  # idle | downloading | extracting | applying | done | error
    progress: float = 0.0
    message: str = ""
    target_version: str = ""
    restart_required: bool = False
    error: Optional[str] = None
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "progress": round(self.progress, 1),
            "message": self.message,
            "target_version": self.target_version,
            "restart_required": self.restart_required,
            "error": self.error,
            "updated_at": self.updated_at,
        }


class UpdateManager:
    def __init__(self, repo: str = P.REPO_SLUG) -> None:
        self.repo = repo
        self.progress = UpdateProgress()
        self._lock = asyncio.Lock()
        self._task: Optional[asyncio.Task] = None

    async def check_for_updates(self, timeout: float = 10.0) -> Dict[str, Any]:
        current = get_current_version()
        url = f"https://api.github.com/repos/{self.repo}/releases/latest"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": f"JeverationStudio/{current}",
        }
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 404:
                    return {
                        "ok": True,
                        "repo": self.repo,
                        "current_version": current,
                        "latest_version": current,
                        "update_available": False,
                        "message": "No published release found on GitHub.",
                        "html_url": f"https://github.com/{self.repo}/releases",
                    }
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            logger.warning("GitHub update check failed: %s", exc)
            return {
                "ok": False,
                "repo": self.repo,
                "current_version": current,
                "latest_version": current,
                "update_available": False,
                "error": f"Cannot reach GitHub Releases: {exc}",
                "html_url": f"https://github.com/{self.repo}/releases",
            }

        tag = str(data.get("tag_name") or "").strip()
        latest = tag.lstrip("vV") or current
        update_avail = is_newer_version(latest, current)

        picked = select_release_asset(data.get("assets") or [])
        asset_url = picked.get("browser_download_url") if picked else None
        asset_name = str(picked.get("name") or "") if picked else None
        asset_size = int(picked.get("size") or 0) if picked else 0

        if not asset_url and data.get("zipball_url"):
            asset_url = data["zipball_url"]
            asset_name = f"Jeveration-Studio-{latest}-source.zip"

        return {
            "ok": True,
            "repo": self.repo,
            "current_version": current,
            "latest_version": latest,
            "update_available": update_avail,
            "release_name": data.get("name") or tag,
            "release_notes": data.get("body") or "",
            "published_at": data.get("published_at") or "",
            "html_url": data.get("html_url") or f"https://github.com/{self.repo}/releases",
            "asset_url": asset_url,
            "asset_name": asset_name,
            "asset_size": asset_size,
            "frozen": getattr(sys, "frozen", False),
        }

    def _is_allowed_url(self, asset_url: str) -> bool:
        parsed = urlparse(asset_url)
        repo_lc = self.repo.lower()
        path_lc = (parsed.path or "").lower()
        host_lc = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and (
            (host_lc in {"github.com", "codeload.github.com"} and path_lc.startswith(f"/{repo_lc}/"))
            or (host_lc == "api.github.com" and path_lc.startswith(f"/repos/{repo_lc}/"))
            or host_lc in {"objects.githubusercontent.com", "release-assets.githubusercontent.com"}
        )

    async def start_update(self, asset_url: Optional[str] = None, target_version: str = "") -> Dict[str, Any]:
        async with self._lock:
            if self._task and not self._task.done():
                return {"started": False, "message": "An update is already running", "state": self.progress.to_dict()}

            if getattr(sys, "frozen", False):
                info = await self.check_for_updates()
                return {
                    "started": False,
                    "manual_url": info.get("html_url") or f"https://github.com/{self.repo}/releases/latest",
                    "message": "Packaged executable builds must be updated from the GitHub Releases page.",
                    "state": self.progress.to_dict(),
                }

            if not asset_url:
                info = await self.check_for_updates()
                if not info.get("ok"):
                    return {"started": False, "message": info.get("error", "Update check failed")}
                if not info.get("update_available"):
                    return {"started": False, "message": "Jeveration Studio is already up to date."}
                asset_url = info.get("asset_url")
                target_version = info.get("latest_version", "")

            if not asset_url or not self._is_allowed_url(asset_url):
                return {
                    "started": False,
                    "message": f"Update URL rejected: only official {self.repo} GitHub Releases are allowed.",
                }

            self.progress = UpdateProgress(
                status="downloading",
                progress=5.0,
                message="Starting update download...",
                target_version=target_version,
            )
            self._task = asyncio.create_task(self._run_update(asset_url, target_version))
            return {"started": True, "state": self.progress.to_dict()}

    async def _run_update(self, asset_url: str, target_version: str) -> None:
        temp_dir = P.ROOT / "data" / "tmp_update" / f"upd_{int(time.time())}"
        pkg_path = temp_dir / "release_pkg"
        extract_dir = temp_dir / "extracted"
        try:
            temp_dir.mkdir(parents=True, exist_ok=True)
            headers = {"User-Agent": f"JeverationStudio/{get_current_version()}"}
            async with httpx.AsyncClient(timeout=180.0, follow_redirects=True) as client:
                async with client.stream("GET", asset_url, headers=headers) as resp:
                    resp.raise_for_status()
                    total = int(resp.headers.get("content-length") or 0)
                    downloaded = 0
                    with open(pkg_path, "wb") as f:
                        async for chunk in resp.aiter_bytes(chunk_size=1024 * 64):
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total > 0:
                                self.progress.progress = min(60.0, 5.0 + (downloaded / total) * 55.0)
                                self.progress.message = f"Downloading ({downloaded / (1024*1024):.1f} MB)..."
                            self.progress.updated_at = time.time()

            self.progress.status = "extracting"
            self.progress.progress = 65.0
            self.progress.message = "Extracting update package..."
            self.progress.updated_at = time.time()

            await asyncio.to_thread(self._extract_and_apply, pkg_path, extract_dir, target_version)

            self.progress.status = "done"
            self.progress.progress = 100.0
            self.progress.restart_required = True
            self.progress.message = (
                f"Updated to v{target_version or get_current_version()}. Restart Jeveration Studio to apply changes."
            )
            self.progress.updated_at = time.time()
        except Exception as exc:
            logger.exception("Update failed")
            self.progress.status = "error"
            self.progress.error = str(exc)
            self.progress.message = f"Update failed: {exc}"
            self.progress.updated_at = time.time()
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _extract_and_apply(self, pkg_path: Path, extract_dir: Path, target_version: str) -> None:
        base_extract = extract_dir.resolve()
        base_extract.mkdir(parents=True, exist_ok=True)
        with open(pkg_path, "rb") as fh:
            magic = fh.read(2)
        if magic == b"\x1f\x8b":
            with tarfile.open(pkg_path, "r:gz") as tf:
                for member in tf.getmembers():
                    target = (base_extract / member.name).resolve()
                    if not target.is_relative_to(base_extract) or member.issym() or member.islnk():
                        raise ValueError(f"Unsafe TAR entry: {member.name}")
                try:
                    tf.extractall(base_extract, filter="data")
                except TypeError:
                    tf.extractall(base_extract)
        else:
            with zipfile.ZipFile(pkg_path, "r") as zf:
                for member in zf.infolist():
                    target = (base_extract / member.filename).resolve()
                    if not target.is_relative_to(base_extract):
                        raise ValueError(f"Unsafe ZIP entry: {member.filename}")
                zf.extractall(base_extract)

        entries = list(extract_dir.iterdir())
        source_root = entries[0] if len(entries) == 1 and entries[0].is_dir() else extract_dir

        self.progress.status = "applying"
        self.progress.progress = 80.0
        self.progress.message = "Backing up studio.toml and applying files..."
        self.progress.updated_at = time.time()

        cfg_path = P.ROOT / "studio.toml"
        if cfg_path.exists():
            P.BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(cfg_path, P.BACKUPS_DIR / f"studio.toml.bak-{get_current_version()}-{int(time.time())}")

        for item in source_root.iterdir():
            if item.name in PRESERVE_DIRS or item.name in PRESERVE_FILES:
                continue
            dest = P.ROOT / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.exe", "*.dll"))
            else:
                shutil.copy2(item, dest)

        if os.name != "nt":
            for script in (P.ROOT / "start.sh", P.ROOT / "setup.sh", P.ROOT / "gguf_src" / "tools" / "build_helper.sh"):
                if script.exists():
                    script.chmod(script.stat().st_mode | 0o111)

        if target_version:
            (P.ROOT / "VERSION").write_text(target_version.strip() + "\n", encoding="utf-8")


update_manager = UpdateManager()
