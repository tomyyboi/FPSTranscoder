from __future__ import annotations

import json
import os
import platform
import shutil
import stat
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from processor import BASE_DIR, find_rife_binary, find_rife_model

GITHUB_API_URL = "https://api.github.com/repos/nihui/rife-ncnn-vulkan/releases/latest"
TARGET_DIR = BASE_DIR / "tools" / "rife-ncnn-vulkan"


def _detect_asset_keyword() -> str | None:
    system = platform.system().lower()
    if system == "windows":
        return "windows"
    if system == "darwin":
        return "macos"
    if system == "linux":
        return "ubuntu"
    return None


def _pick_asset(assets: list[dict], keyword: str) -> dict | None:
    for asset in assets:
        name = str(asset.get("name", "")).lower()
        if keyword in name and name.endswith(".zip"):
            return asset
    return None


def _download_with_progress(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "FPSTranscoder/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        chunk_size = 1024 * 256
        last_pct = -1
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            out.write(chunk)
            downloaded += len(chunk)
            if total > 0:
                pct = int((downloaded / total) * 100)
                if pct >= last_pct + 10 or pct == 100:
                    last_pct = pct
                    print(f"  Telechargement RIFE : {pct}% ({downloaded // (1024*1024)}/{total // (1024*1024)} Mo)")


def install_rife() -> int:
    existing = find_rife_binary()
    if existing:
        model = find_rife_model(existing)
        model_label = model.name if model else "default"
        print(f"[RIFE] Deja installe : {existing} (modele : {model_label})")
        return 0

    keyword = _detect_asset_keyword()
    if not keyword:
        print(f"[RIFE] OS non pris en charge pour le telechargement automatique : {platform.system()}")
        return 0

    print("[RIFE] Absent de la machine. Recherche de la derniere version rife-ncnn-vulkan...")
    try:
        req = urllib.request.Request(GITHUB_API_URL, headers={"User-Agent": "FPSTranscoder/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            release = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"[RIFE] Impossible de contacter GitHub ({exc}). L'application demarrera sans RIFE.")
        return 0

    asset = _pick_asset(release.get("assets", []), keyword)
    if not asset:
        print(f"[RIFE] Aucune archive trouvée pour '{keyword}' dans la release {release.get('tag_name', '')}.")
        return 0

    download_url = asset["browser_download_url"]
    print(f"[RIFE] Telechargement de {asset['name']}...")

    TARGET_DIR.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        zip_path = tmp_path / asset["name"]
        try:
            _download_with_progress(download_url, zip_path)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"[RIFE] Echec du telechargement ({exc}). L'application demarrera sans RIFE.")
            return 0

        extract_dir = tmp_path / "extracted"
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)

        entries = list(extract_dir.iterdir())
        source_root = entries[0] if len(entries) == 1 and entries[0].is_dir() else extract_dir

        if TARGET_DIR.exists():
            shutil.rmtree(TARGET_DIR, ignore_errors=True)
        shutil.copytree(source_root, TARGET_DIR)

    exe_name = "rife-ncnn-vulkan.exe" if os.name == "nt" else "rife-ncnn-vulkan"
    exe_path = TARGET_DIR / exe_name
    if exe_path.is_file() and os.name != "nt":
        exe_path.chmod(exe_path.stat().st_mode | stat.S_IEXEC)

    if find_rife_binary():
        print(f"[RIFE] Installation terminee dans {TARGET_DIR}")
    else:
        print(f"[RIFE] Archive extraite dans {TARGET_DIR}, mais binaire introuvable.")
    return 0


if __name__ == "__main__":
    sys.exit(install_rife())
