"""Verify 100% IT/EN i18n key parity and HTML data-i18n references."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_studio_i18n_parity():
    i18n_path = ROOT / "ui" / "web" / "i18n.json"
    html_path = ROOT / "ui" / "web" / "index.html"
    data = json.loads(i18n_path.read_text(encoding="utf-8"))

    assert set(data.keys()) == {"it", "en"}
    it_keys = set(data["it"].keys())
    en_keys = set(data["en"].keys())

    assert it_keys == en_keys, f"Mismatch it^en: {it_keys ^ en_keys}"
    for lang, tbl in data.items():
        for k, v in tbl.items():
            assert isinstance(v, str) and v.strip(), f"Empty value in {lang}[{k}]"

    html = html_path.read_text(encoding="utf-8")
    refs = set(re.findall(r'data-i18n(?:-[a-z]+)?="([^"]+)"', html))
    missing = refs - it_keys
    assert not missing, f"Missing i18n keys referenced in index.html: {missing}"
