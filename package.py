"""Cree une archive FPSTranscoder.zip propre (sans .venv, __pycache__ ni outils telecharges)."""

from __future__ import annotations

import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_ZIP = BASE_DIR / "FPSTranscoder.zip"

EXCLUDE_DIRS = {".venv", "__pycache__", ".git", "tools"}
EXCLUDE_FILES = {"FPSTranscoder.zip"}
EXCLUDE_EXTS = {".pyc", ".pyo"}


def main() -> None:
    count = 0
    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(BASE_DIR.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(BASE_DIR)
            if any(part in EXCLUDE_DIRS for part in rel.parts):
                continue
            if path.name in EXCLUDE_FILES or path.suffix.lower() in EXCLUDE_EXTS:
                continue
            zf.write(path, arcname=str(Path("FPSTranscoder") / rel))
            count += 1
    size_kb = OUTPUT_ZIP.stat().st_size // 1024
    print(f"[OK] {OUTPUT_ZIP.name} cree ({count} fichiers, {size_kb} Ko)")


if __name__ == "__main__":
    main()
