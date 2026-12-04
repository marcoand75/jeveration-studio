#!/usr/bin/env python3
"""Scrive i contatori direttamente nell'HTML (elementi con data-stat).

Uso: python tools/update_stats.py [--tests N]
"""
import argparse
import json
import re
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", type=int, help="numero di test, preso dal tuo test runner")
    args = ap.parse_args()
    cfg = json.loads(Path("site.config.json").read_text(encoding="utf-8"))
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise SystemExit("clone shallow: il conteggio dei commit sarebbe errato")

    site = Path(cfg["siteDir"]).as_posix().rstrip("/") + "/"
    files = [f for f in git("ls-files", "-z").split("\0") if f and not f.startswith(site)]
    ext = tuple(cfg.get("locExtensions", [".ts", ".tsx", ".js", ".py", ".rs", ".kt", ".css", ".html"]))
    loc = sum(
        len(Path(f).read_text(encoding="utf-8", errors="ignore").splitlines())
        for f in files if f.endswith(ext) and Path(f).is_file()
    )
    stats = {"commits": int(git("rev-list", "--count", "HEAD")), "files": len(files), "loc": loc}
    if args.tests is not None:
        stats["tests"] = args.tests

    for page in Path(cfg["siteDir"]).rglob("*.html"):
        old = new = page.read_text(encoding="utf-8")
        for key, value in stats.items():
            new = re.sub(rf'(data-stat="{key}"[^>]*>)[^<]*(<)', rf"\g<1>{value}\g<2>", new)
        if new != old:
            page.write_text(new, encoding="utf-8")
    print(stats)


if __name__ == "__main__":
    main()