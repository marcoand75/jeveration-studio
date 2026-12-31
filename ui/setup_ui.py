"""Entry point for Engine & Setup mode (`--tab setup` or `--check` CLI)."""
from __future__ import annotations

import argparse
import sys
from typing import Optional

from ui.desktop import launch_studio
from ui.setup_checks import checks


def print_checks() -> int:
    rows = checks()
    req_ok = True
    for r in rows:
        tag = "OK  " if r["ok"] else ("OPT " if r.get("optional") else "MISS")
        if not r["ok"] and not r.get("optional"):
            req_ok = False
        print(f"[{tag}] {r['name']}: {r['detail']}")
    return 0 if req_ok else 1


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Jeveration Studio Setup Wizard & Requirements Check")
    ap.add_argument("--check", action="store_true", help="Print CLI checklist status and exit")
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--no-desktop", action="store_true")
    ap.add_argument("--no-tray", action="store_true")
    args = ap.parse_args(argv)
    if args.check:
        return print_checks()
    return launch_studio(
        host=args.host,
        port=args.port,
        initial_tab="setup",
        no_desktop=args.no_desktop,
        no_tray=args.no_tray,
    )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
