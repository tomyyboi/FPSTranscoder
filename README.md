# FPS Transcoder

Lightweight local web tool (Windows & macOS) to convert the framerate of an AI video clip (e.g. 24 fps) or image sequence, or resynchronize it frame-accurately to the duration, framerate (e.g. 25 fps), and exact frame count of an original source clip, using FFmpeg (`minterpolate` / `blend`) or **RIFE Vulkan** (lightweight AI, no PyTorch/CUDA required).

## Features

- **Sync mode**: matches an AI clip to the duration, FPS, and exact frame count of a Source Clip (with optional audio remux).
- **Standalone mode**: converts an AI clip without a Source Clip to a target FPS (`23.976`, `24`, `25`, `29.97`, `30`, `50`, `59.94`, `60 fps`).
- **Image sequences**: supports multiple images, folder drag & drop, or `.zip` archives as input, and lossless PNG sequence (`.zip`) export.
- **Interpolation engines**: `blend`, `minterpolate` (`fast` / `balanced` / `high`), and **RIFE Vulkan**.
- **Color fidelity**: preserves color tags and matrix/range (`bt709`, `tv`/`pc`).
- **Export formats**: H.264 `.mp4` (CRF 16), Apple ProRes 422 HQ `.mov` (10-bit), or PNG sequence `.zip`.
- **Multilingual UI**: English (default), French, and Spanish.
- **Auto-updates** on startup.

## Installation & Usage

### Windows
1. Download the project (**Code → Download ZIP**) and **extract all** files (do not run directly from WinRAR/File Explorer).
2. Double-click **`run.bat`**.
   - Automatically installs **FFmpeg**, **Python 3.12** (if missing), Python dependencies, and **RIFE Vulkan**.
3. Your browser opens automatically at `http://127.0.0.1:8000`.

### macOS
1. Download and extract the `FPSTranscoder` folder.
2. In Terminal:
   ```bash
   cd FPSTranscoder
   chmod +x run.sh
   ./run.sh
   ```
   - Automatically installs **FFmpeg** (via Homebrew if available), Python dependencies, and **RIFE Vulkan**.

> Keep the terminal window open while using the tool; closing it stops the server.

## Manual Installation

- **FFmpeg:** `winget install Gyan.FFmpeg` (Windows) or `brew install ffmpeg` (macOS).
- **Run:**
  ```bash
  python -m pip install -r requirements.txt
  python -m uvicorn app:app --host 127.0.0.1 --port 8000
  ```
