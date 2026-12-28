# FPS Transcoder

Outil web local (Windows & macOS) pour convertir le framerate d'un rush vidéo IA (ex. 24 fps) ou le resynchroniser frame-accurate sur la durée, le framerate (ex. 25 fps) et le nombre exact de frames d'un rush source original, via FFmpeg (`minterpolate` / `blend`) ou **RIFE Vulkan** (IA légère, sans PyTorch/CUDA).

## Fonctionnalités

- **Mode synchro** : aligne un Rush IA sur la durée, le FPS et le nombre exact de frames d'un Rush Source (avec remux audio optionnel).
- **Mode autonome** : convertit un Rush IA seul vers le FPS cible choisi (`24`, `25`, `29.97`, `30`, `50`, `60 fps`).
- **Moteurs d'interpolation** : `blend`, `minterpolate` (`fast` / `balanced` / `high`) et **RIFE Vulkan**.
- **Fidélité colorimétrique** : préservation des tags et matrices couleur (`bt709`, plage `tv`/`pc`).
- **Export** : H.264 `.mp4` (CRF 16) ou Apple ProRes 422 HQ `.mov` (10-bit).
- **Mises à jour automatiques** au lancement.

## Installation & utilisation

### Windows
1. Télécharger le projet (**Code → Download ZIP**) et **extraire tout** le dossier (ne pas lancer depuis WinRAR/Explorateur).
2. Double-cliquer sur **`run.bat`**.
   - Installe automatiquement **FFmpeg**, **Python 3.12** (si absent), les dépendances et **RIFE Vulkan**.
3. Le navigateur s'ouvre automatiquement sur `http://127.0.0.1:8000`.

### macOS
1. Télécharger et extraire le dossier `FPSTranscoder`.
2. Dans le Terminal :
   ```bash
   cd FPSTranscoder
   chmod +x run.sh
   ./run.sh
   ```
   - Installe automatiquement **FFmpeg** (via Homebrew si présent), les dépendances et **RIFE Vulkan**.

> Laisser la fenêtre terminal ouverte pendant l'utilisation ; la fermer arrête le serveur.

## Installation manuelle

- **FFmpeg :** `winget install Gyan.FFmpeg` (Windows) ou `brew install ffmpeg` (macOS).
- **Lancement :**
  ```bash
  python -m pip install -r requirements.txt
  python -m uvicorn app:app --host 127.0.0.1 --port 8000
  ```
