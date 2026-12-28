from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "update_config.json"
VERSION_PATH = BASE_DIR / "VERSION"

EXCLUDE_DIRS = {".venv", "__pycache__", ".git", "tools"}
EXCLUDE_FILES = {"update_config.json", "FPSTranscoder.zip"}
EXCLUDE_EXTS = {".pyc", ".pyo"}
USER_AGENT = "FPSTranscoder-Updater/1.0"


def _read_local_version() -> str:
    if VERSION_PATH.is_file():
        return VERSION_PATH.read_text(encoding="utf-8").strip()
    return "0.0.0"


def _load_config() -> dict:
    if not CONFIG_PATH.is_file():
        return {}
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _parse_version(v: str) -> tuple[int, ...] | None:
    cleaned = v.strip().lstrip("vV")
    parts = cleaned.split(".")
    nums: list[int] = []
    for p in parts:
        if not p.isdigit():
            return None
        nums.append(int(p))
    return tuple(nums) if nums else None


def _is_newer(remote: str, local: str) -> bool:
    rv = _parse_version(remote)
    lv = _parse_version(local)
    if rv is not None and lv is not None:
        return rv > lv
    return remote.strip() != local.strip() and bool(remote.strip())


def _file_sha256(path: Path) -> str:
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _http_get_bytes(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _fetch_remote_info(repo: str, branch: str, mode: str) -> tuple[str, str]:
    if mode == "release":
        api_url = f"https://api.github.com/repos/{repo}/releases/latest"
        data = json.loads(_http_get_bytes(api_url, timeout=15).decode("utf-8"))
        tag = str(data.get("tag_name") or "").strip()
        zip_url = str(data.get("zipball_url") or "").strip()
        if not tag or not zip_url:
            raise RuntimeError("Release GitHub invalide (tag_name ou zipball_url manquant).")
        return tag, zip_url

    version_url = f"https://raw.githubusercontent.com/{repo}/{branch}/VERSION"
    remote_version = _http_get_bytes(version_url, timeout=15).decode("utf-8").strip()
    zip_url = f"https://github.com/{repo}/archive/refs/heads/{branch}.zip"
    return remote_version, zip_url


def _copy_update_files(source_root: Path) -> list[str]:
    updated: list[str] = []
    for src in source_root.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(source_root)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if src.name in EXCLUDE_FILES or src.suffix.lower() in EXCLUDE_EXTS:
            continue
        dest = BASE_DIR / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        updated.append(rel.as_posix())
    return updated


def check_and_update() -> int:
    cfg = _load_config()
    repo = str(cfg.get("repo") or "").strip().strip("/")
    branch = str(cfg.get("branch") or "main").strip()
    mode = str(cfg.get("mode") or "branch").strip().lower()

    if not repo:
        return 0

    local_version = _read_local_version()
    print(f"[UPDATE] Version locale : {local_version} — verification sur {repo}...")

    try:
        remote_version, zip_url = _fetch_remote_info(repo, branch, mode)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
        print(f"[UPDATE] Verification impossible ({exc}). Demarrage avec la version locale.")
        return 0

    if not _is_newer(remote_version, local_version):
        print(f"[UPDATE] A jour ({local_version}).")
        return 0

    print(f"[UPDATE] Nouvelle version detectee : {local_version} -> {remote_version}. Telechargement...")
    req_before = _file_sha256(BASE_DIR / "requirements.txt")

    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            zip_path = tmp_path / "update.zip"
            zip_path.write_bytes(_http_get_bytes(zip_url, timeout=60))

            extract_dir = tmp_path / "extracted"
            extract_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(extract_dir)

            entries = list(extract_dir.iterdir())
            source_root = entries[0] if len(entries) == 1 and entries[0].is_dir() else extract_dir
            updated = _copy_update_files(source_root)
    except (urllib.error.URLError, TimeoutError, OSError, zipfile.BadZipFile) as exc:
        print(f"[UPDATE] Echec de la mise a jour ({exc}). Demarrage avec la version locale.")
        return 0

    run_sh = BASE_DIR / "run.sh"
    if os.name != "nt" and run_sh.is_file():
        run_sh.chmod(run_sh.stat().st_mode | stat.S_IEXEC)

    req_after = _file_sha256(BASE_DIR / "requirements.txt")
    if req_after != req_before:
        print("[UPDATE] requirements.txt modifie — mise a jour des dependances Python...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(BASE_DIR / "requirements.txt")],
            check=False,
        )

    print(f"[UPDATE] Mise a jour terminee ({len(updated)} fichiers -> v{remote_version}).")
    if "run.bat" in updated and os.name == "nt":
        print("[UPDATE] run.bat a ete mis a jour : si besoin, fermez et relancez run.bat.")
    return 0


if __name__ == "__main__":
    sys.exit(check_and_update())
