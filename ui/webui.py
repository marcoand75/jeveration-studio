"""Entry point for the Studio UI (FastAPI + pywebview/browser)."""
from __future__ import annotations

import sys
from typing import Optional

from ui.desktop import main as desktop_main


def main(argv: Optional[list[str]] = None) -> int:
    return desktop_main(argv)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
