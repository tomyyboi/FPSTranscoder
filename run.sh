#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "[FFmpeg] Installation automatique via Homebrew..."
    brew install ffmpeg
  else
    echo "[ERREUR] ffmpeg et/ou ffprobe introuvable(s) dans le PATH."
    echo "Installez Homebrew puis FFmpeg : brew install ffmpeg"
    exit 1
  fi
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "[ERREUR] Python 3.10+ requis (https://www.python.org/downloads/ ou 'brew install python')."
  exit 1
fi

if [ -x ".venv/bin/python" ]; then
  if ! .venv/bin/python -c "import fastapi, uvicorn, multipart, jinja2" >/dev/null 2>&1; then
    echo "[Python] Environnement virtuel invalide ou copie d'un autre Mac. Recreation..."
    rm -rf ".venv"
  fi
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "[Python] Creation de l'environnement virtuel..."
  "$PYTHON_BIN" -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

.venv/bin/python update.py
.venv/bin/python install_rife.py

if command -v open >/dev/null 2>&1; then
  (
    for _ in $(seq 1 30); do
      if curl -fsS "http://127.0.0.1:8000/api/health" >/dev/null 2>&1; then
        open "http://127.0.0.1:8000"
        break
      fi
      sleep 0.5
    done
  ) &
fi

exec .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000
