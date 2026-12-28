@echo off
setlocal
cd /d "%~dp0"

if not exist "requirements.txt" (
    echo [ERREUR] Fichiers du projet introuvables.
    echo Vous avez probablement lance run.bat directement depuis le ZIP ^(WinRAR / Explorateur^).
    echo Extrayez d'abord TOUT le contenu de FPSTranscoder.zip dans un dossier, puis relancez run.bat.
    pause
    exit /b 1
)

call :ensure_ffmpeg
if errorlevel 1 (
    pause
    exit /b 1
)

call :ensure_venv
if errorlevel 1 (
    pause
    exit /b 1
)

".venv\Scripts\python.exe" update.py
".venv\Scripts\python.exe" install_rife.py

start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for ($i=0; $i -lt 30; $i++) { try { Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/health' -UseBasicParsing -TimeoutSec 1 | Out-Null; Start-Process 'http://127.0.0.1:8000'; break } catch { Start-Sleep -Milliseconds 500 } }"

".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000
if errorlevel 1 (
    echo.
    echo [ERREUR] Le serveur s'est arrete avec une erreur.
    pause
    exit /b 1
)
endlocal
exit /b 0

:ensure_venv
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import fastapi, uvicorn, multipart, jinja2" >nul 2>&1
    if not errorlevel 1 exit /b 0
    echo [Python] Environnement virtuel existant invalide ou copie d'un autre PC. Recreation...
    rmdir /s /q ".venv" >nul 2>&1
)

call :ensure_python
if errorlevel 1 exit /b 1

echo [Python] Creation de l'environnement virtuel...
python -m venv .venv
if errorlevel 1 (
    echo [ERREUR] Echec de creation du .venv.
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 (
    echo [ERREUR] Echec de mise a jour de pip.
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERREUR] Echec d'installation des dependances Python.
    exit /b 1
)
exit /b 0

:ensure_python
where python >nul 2>&1
if not errorlevel 1 (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
    if not errorlevel 1 exit /b 0
)

echo [Python] Python 3.10+ introuvable dans le PATH.
where winget >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] winget est introuvable.
    echo Installez Python 3.12 depuis https://www.python.org/downloads/ (cochez "Add Python to PATH").
    exit /b 1
)

echo [Python] Installation automatique de Python 3.12 via winget...
winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation de Python via winget.
    echo Installez-le manuellement depuis https://www.python.org/downloads/ (cochez "Add Python to PATH").
    exit /b 1
)

echo [Python] Rechargement du PATH de la session...
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%P"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python installe mais introuvable dans le PATH. Fermez et relancez run.bat.
    exit /b 1
)
echo [Python] Pret.
exit /b 0

:ensure_ffmpeg
where ffmpeg >nul 2>&1 && where ffprobe >nul 2>&1
if not errorlevel 1 exit /b 0

echo [FFmpeg] ffmpeg/ffprobe introuvable dans le PATH.
where winget >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] winget est introuvable. Installez FFmpeg manuellement : winget install Gyan.FFmpeg
    exit /b 1
)

echo [FFmpeg] Installation automatique de Gyan.FFmpeg via winget...
winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation de Gyan.FFmpeg via winget.
    exit /b 1
)

echo [FFmpeg] Rechargement du PATH de la session...
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%P"

where ffmpeg >nul 2>&1 && where ffprobe >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] FFmpeg installe mais introuvable dans le PATH. Fermez et relancez run.bat.
    exit /b 1
)
echo [FFmpeg] Pret.
exit /b 0
