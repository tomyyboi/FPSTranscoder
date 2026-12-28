# FPS Transcoder

Outil web local (Windows & macOS) pour resynchroniser un rush vidéo IA (ex. 24 fps) sur la durée, le framerate (ex. 25 fps) et le nombre exact de frames d'un rush source original (FFmpeg `minterpolate` ou IA légère **RIFE Vulkan**).

## Installation & lancement en 1 clic

### Windows
1. Décompresser le dossier `FPSTranscoder`.
2. Double-cliquer sur **`run.bat`**.
   - Tout est installé automatiquement au premier lancement : **FFmpeg** (`Gyan.FFmpeg` via `winget`), **Python 3.12** si absent, l'environnement `.venv`, les dépendances Python et **RIFE Vulkan** (`rife-ncnn-vulkan`).
3. Le navigateur s'ouvre automatiquement sur `http://127.0.0.1:8000` dès que le serveur est prêt.

### macOS
1. Décompresser le dossier `FPSTranscoder`.
2. Dans le Terminal :
   ```bash
   cd FPSTranscoder
   chmod +x run.sh
   ./run.sh
   ```
   - Installe automatiquement **FFmpeg** (via Homebrew si présent), le `.venv`, les dépendances Python et **RIFE Vulkan**.

> Note : laisser la fenêtre terminal ouverte pendant l'utilisation de l'outil ; fermer la fenêtre arrête le serveur.

## Mises à jour automatiques (GitHub)

1. Renseigner le dépôt dans `update_config.json` (ex. `"repo": "ton-pseudo/FPSTranscoder"`).
2. Envoyer le zip initial (`python package.py`) une seule fois à tes amis.
3. Pour publier une mise à jour : incrémenter `VERSION` (ex. `1.0.1`) puis `git push`.
   - Au prochain lancement de `run.bat` ou `run.sh`, `update.py` met automatiquement à jour le code (et `requirements.txt` si modifié) sans toucher à `.venv`, `tools/` ni `update_config.json`.
   - Option `"mode": "release"` disponible dans `update_config.json` pour suivre uniquement les GitHub Releases.

## Partager l'outil à quelqu'un

Pour générer un zip propre (sans `.venv`, `__pycache__` ni `tools/`) :
```bash
python package.py
```
Envoie le fichier `FPSTranscoder.zip` généré.

## Installation manuelle (avancé)

- **FFmpeg :** `winget install Gyan.FFmpeg` (Windows) ou `brew install ffmpeg` (macOS).
- **Lancement :**
  ```bash
  python -m pip install -r requirements.txt
  python -m uvicorn app:app --host 127.0.0.1 --port 8000
  ```
