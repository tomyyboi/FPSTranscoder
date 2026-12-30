from __future__ import annotations

import asyncio
import json
import re
import shutil
import sys
import tempfile
import threading
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from processor import (
    IMAGE_EXTENSIONS,
    QUALITY_PRESETS,
    FFmpegNotFoundError,
    VideoMetadata,
    build_ffmpeg_command,
    build_output_filename,
    check_ffmpeg_tools,
    extract_zip_images,
    get_rife_status,
    natural_sort_key,
    prepare_image_sequence,
    probe_video,
    run_rife_transcode,
    run_transcode,
    zip_png_sequence,
)

BASE_DIR = Path(__file__).resolve().parent
TMP_ROOT = Path(tempfile.gettempdir()) / "fps_transcoder_jobs"
VERSION_FILE = BASE_DIR / "VERSION"
APP_VERSION = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.is_file() else "0.0.0"


@dataclass
class JobState:
    job_id: str
    job_dir: Path
    source_path: Optional[Path]
    ai_path: Path
    source_meta: VideoMetadata
    ai_meta: VideoMetadata
    standalone: bool = False
    ai_is_sequence: bool = False
    status: str = "analyzed"  # analyzed | processing | completed | error | cancelled
    progress: dict[str, Any] = field(
        default_factory=lambda: {
            "frame": 0,
            "total_frames": 0,
            "percent": 0.0,
            "fps": 0.0,
            "speed": "N/A",
            "eta_seconds": None,
        }
    )
    output_path: Optional[Path] = None
    output_filename: Optional[str] = None
    output_meta: Optional[VideoMetadata] = None
    error: Optional[str] = None
    cancel_requested: bool = False
    created_at: float = field(default_factory=time.time)
    version: int = 0


jobs: dict[str, JobState] = {}
jobs_lock = threading.Lock()
ffmpeg_info: dict[str, str] = {}


def _cleanup_job_dir(job_id: str) -> bool:
    with jobs_lock:
        job = jobs.pop(job_id, None)
    if job and job.job_dir.exists():
        shutil.rmtree(job.job_dir, ignore_errors=True)
        return True
    candidate = TMP_ROOT / job_id
    if candidate.exists():
        shutil.rmtree(candidate, ignore_errors=True)
        return True
    return False


def _cleanup_all_jobs() -> int:
    with jobs_lock:
        job_ids = list(jobs.keys())
        for jid in job_ids:
            jobs[jid].cancel_requested = True
        jobs.clear()
    removed = 0
    if TMP_ROOT.exists():
        for child in TMP_ROOT.iterdir():
            if child.is_dir():
                shutil.rmtree(child, ignore_errors=True)
                removed += 1
    return max(removed, len(job_ids))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global ffmpeg_info
    try:
        ffmpeg_info = check_ffmpeg_tools()
    except FFmpegNotFoundError as exc:
        print(f"\n[ERREUR] {exc}\n", file=sys.stderr)
        raise SystemExit(1) from exc

    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    # Clean leftover temporary folders from previous sessions
    for child in TMP_ROOT.iterdir():
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)

    yield

    _cleanup_all_jobs()


app = FastAPI(title="FPS Transcoder", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


class ProcessRequest(BaseModel):
    quality: str = "balanced"
    codec: str = "h264"
    remux_audio: bool = True
    target_fps: Optional[str] = None
    source_fps: Optional[str] = None


class UpdateFpsRequest(BaseModel):
    target_fps: Optional[str] = None
    source_fps: Optional[str] = None


async def _save_upload(upload: UploadFile, target: Path) -> None:
    chunk_size = 1024 * 1024  # 1 MB
    with target.open("wb") as out:
        while True:
            chunk = await upload.read(chunk_size)
            if not chunk:
                break
            out.write(chunk)
    await upload.close()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "presets": QUALITY_PRESETS,
            "ffmpeg_version": ffmpeg_info.get("ffmpeg_version", ""),
            "rife_status": get_rife_status(),
            "app_version": APP_VERSION,
        },
    )


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": APP_VERSION, **ffmpeg_info, "rife": get_rife_status()}


TARGET_FPS_MAP: dict[str, tuple[str, float, str]] = {
    "24": ("24/1", 24.0, "24"),
    "23.976": ("24000/1001", 24000 / 1001, "23.976"),
    "25": ("25/1", 25.0, "25"),
    "29.97": ("30000/1001", 30000 / 1001, "29.97"),
    "30": ("30/1", 30.0, "30"),
    "50": ("50/1", 50.0, "50"),
    "59.94": ("60000/1001", 60000 / 1001, "59.94"),
    "60": ("60/1", 60.0, "60"),
}


def _build_virtual_source_meta(ai_meta: VideoMetadata, target_fps_str: str) -> VideoMetadata:
    key = (target_fps_str or "25").strip()
    if key in TARGET_FPS_MAP:
        r_frame_rate, fps, fps_label = TARGET_FPS_MAP[key]
    else:
        try:
            frac = Fraction(key).limit_denominator(1001)
            fps = float(frac)
            if fps <= 0 or fps > 240:
                raise ValueError("FPS hors plage (1–240).")
            r_frame_rate = f"{frac.numerator}/{frac.denominator}"
            fps_label = str(int(round(fps))) if abs(fps - round(fps)) < 1e-3 else f"{fps:.3f}".rstrip("0").rstrip(".")
        except Exception as exc:
            raise ValueError(f"FPS cible invalide : {target_fps_str}") from exc

    nb_frames = max(1, int(round(ai_meta.duration * fps)))
    return VideoMetadata(
        filename=f"Cible virtuelle ({fps_label} fps)",
        duration=ai_meta.duration,
        r_frame_rate=r_frame_rate,
        fps=fps,
        fps_label=fps_label,
        nb_frames=nb_frames,
        width=ai_meta.width,
        height=ai_meta.height,
        video_codec=ai_meta.video_codec,
        has_audio=ai_meta.has_audio,
        audio_codec=ai_meta.audio_codec,
        file_size_bytes=ai_meta.file_size_bytes,
        color_space=ai_meta.color_space,
        color_transfer=ai_meta.color_transfer,
        color_primaries=ai_meta.color_primaries,
        color_range=ai_meta.color_range,
    )


@app.post("/api/analyze")
async def analyze(request: Request):
    form = await request.form(max_files=100000, max_fields=100000)

    raw_ai_file = form.get("ai_file")
    ai_file: Optional[UploadFile] = raw_ai_file if hasattr(raw_ai_file, "filename") else None
    raw_ai_files = form.getlist("ai_files")
    ai_files: list[UploadFile] = [u for u in raw_ai_files if hasattr(u, "filename")]
    raw_source_file = form.get("source_file")
    source_file: Optional[UploadFile] = raw_source_file if hasattr(raw_source_file, "filename") else None
    target_fps_val = form.get("target_fps")
    target_fps: Optional[str] = str(target_fps_val) if target_fps_val is not None else None
    source_fps_val = form.get("source_fps")
    source_fps: Optional[str] = str(source_fps_val) if source_fps_val is not None else None

    job_id = uuid.uuid4().hex[:12]
    job_dir = TMP_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    uploads: list[UploadFile] = []
    if ai_files:
        uploads.extend([u for u in ai_files if u and u.filename])
    if ai_file and ai_file.filename:
        uploads.append(ai_file)
    if not uploads:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="Aucun Rush IA ou suite d'images fourni.")

    has_source = source_file is not None and bool(source_file.filename)
    source_path: Optional[Path] = None
    ai_is_sequence = False

    def _is_image_upload(u: UploadFile) -> bool:
        return Path(u.filename or "").suffix.lower() in IMAGE_EXTENSIONS

    def _is_zip_upload(u: UploadFile) -> bool:
        return Path(u.filename or "").suffix.lower() == ".zip"

    try:
        if has_source:
            assert source_file is not None
            src_ext = Path(source_file.filename or "source.mp4").suffix or ".mp4"
            source_path = job_dir / f"source{src_ext}"
            await _save_upload(source_file, source_path)

        if len(uploads) == 1 and not _is_image_upload(uploads[0]) and not _is_zip_upload(uploads[0]):
            single = uploads[0]
            ai_ext = Path(single.filename or "ai.mp4").suffix or ".mp4"
            ai_path = job_dir / f"ai{ai_ext}"
            await _save_upload(single, ai_path)
            ai_meta = await asyncio.to_thread(probe_video, ai_path, single.filename or "ai")
        elif len(uploads) == 1 and _is_zip_upload(uploads[0]):
            ai_is_sequence = True
            zip_upload = uploads[0]
            zip_path = job_dir / "input_seq.zip"
            await _save_upload(zip_upload, zip_path)
            raw_dir = job_dir / "seq_raw"
            seq_dir = job_dir / "seq_in"
            image_paths = await asyncio.to_thread(extract_zip_images, zip_path, raw_dir)
            display_name = Path(zip_upload.filename or "sequence.zip").stem
            ai_path, ai_meta = await asyncio.to_thread(
                prepare_image_sequence, image_paths, seq_dir, source_fps or "25", display_name
            )
            shutil.rmtree(raw_dir, ignore_errors=True)
            zip_path.unlink(missing_ok=True)
        else:
            img_uploads = [u for u in uploads if _is_image_upload(u)]
            if not img_uploads:
                raise ValueError("Format non supporté. Fournissez une vidéo, des images ou un .zip d'images.")
            ai_is_sequence = True
            img_uploads.sort(key=lambda u: natural_sort_key(u.filename or ""))
            raw_dir = job_dir / "seq_raw"
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_paths: list[Path] = []
            for idx, u in enumerate(img_uploads, start=1):
                ext = Path(u.filename or "frame.png").suffix.lower()
                dst = raw_dir / f"raw_{idx:08d}{ext}"
                await _save_upload(u, dst)
                raw_paths.append(dst)
            first_stem = Path(img_uploads[0].filename or "sequence").stem
            display_name = f"{re.sub(r'[0-9_.-]+$', '', first_stem) or 'sequence'}_{len(raw_paths)}fr"
            seq_dir = job_dir / "seq_in"
            ai_path, ai_meta = await asyncio.to_thread(
                prepare_image_sequence, raw_paths, seq_dir, source_fps or "25", display_name
            )
            shutil.rmtree(raw_dir, ignore_errors=True)

        if has_source:
            assert source_path is not None and source_file is not None
            source_meta = await asyncio.to_thread(probe_video, source_path, source_file.filename or "source")
        else:
            source_meta = _build_virtual_source_meta(ai_meta, target_fps or "25")
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job = JobState(
        job_id=job_id,
        job_dir=job_dir,
        source_path=source_path,
        ai_path=ai_path,
        source_meta=source_meta,
        ai_meta=ai_meta,
        standalone=not has_source,
        ai_is_sequence=ai_is_sequence,
    )
    job.progress["total_frames"] = source_meta.nb_frames

    with jobs_lock:
        jobs[job_id] = job

    return _serialize_analysis(job)


def _serialize_analysis(job: JobState) -> dict:
    pts_factor = job.source_meta.duration / job.ai_meta.duration
    return {
        "job_id": job.job_id,
        "standalone": job.standalone,
        "ai_is_sequence": job.ai_is_sequence,
        "source": job.source_meta.to_dict(),
        "ai": job.ai_meta.to_dict(),
        "sync_plan": {
            "pts_factor": round(pts_factor, 6),
            "duration_drift_ms": round((job.source_meta.duration - job.ai_meta.duration) * 1000, 2),
            "frame_delta": job.source_meta.nb_frames - job.ai_meta.nb_frames,
            "target_fps": job.source_meta.fps_label,
            "target_frames": job.source_meta.nb_frames,
        },
    }


def _apply_fps_overrides(
    job: JobState,
    source_fps: Optional[str] = None,
    target_fps: Optional[str] = None,
) -> None:
    if job.ai_is_sequence and source_fps:
        r_fr, fps, fps_label = TARGET_FPS_MAP.get(source_fps.strip(), (None, None, None))
        if r_fr is None:
            frac = Fraction(source_fps.strip()).limit_denominator(1001)
            fps = float(frac)
            r_fr = f"{frac.numerator}/{frac.denominator}"
            fps_label = str(int(round(fps))) if abs(fps - round(fps)) < 1e-3 else f"{fps:.3f}".rstrip("0").rstrip(".")
        job.ai_meta.r_frame_rate = r_fr
        job.ai_meta.fps = fps
        job.ai_meta.fps_label = fps_label
        job.ai_meta.duration = job.ai_meta.nb_frames / fps

    if job.standalone and target_fps:
        job.source_meta = _build_virtual_source_meta(job.ai_meta, target_fps)


@app.post("/api/update-fps/{job_id}")
async def update_fps(job_id: str, req: UpdateFpsRequest):
    with jobs_lock:
        job = jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Session introuvable ou expirée.")
        if job.status == "processing":
            raise HTTPException(status_code=409, detail="Impossible de modifier le FPS pendant un traitement.")
        try:
            _apply_fps_overrides(job, source_fps=req.source_fps, target_fps=req.target_fps)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        job.progress["total_frames"] = job.source_meta.nb_frames
        return _serialize_analysis(job)


def _worker_transcode(job: JobState, req: ProcessRequest) -> None:
    try:
        output_filename = build_output_filename(job.ai_meta.filename, job.source_meta, req.codec)
        output_path = job.job_dir / output_filename

        def _on_progress(data: dict) -> None:
            with jobs_lock:
                job.progress = data
                job.version += 1

        audio_source_path = job.ai_path if job.standalone else (job.source_path or job.ai_path)
        if req.quality == "rife":
            run_rife_transcode(
                source_path=audio_source_path,
                ai_path=job.ai_path,
                output_path=output_path,
                job_dir=job.job_dir,
                source_meta=job.source_meta,
                ai_meta=job.ai_meta,
                codec=req.codec,
                remux_audio=req.remux_audio and not job.ai_is_sequence,
                on_progress=_on_progress,
                cancel_check=lambda: job.cancel_requested,
                ai_is_sequence=job.ai_is_sequence,
            )
        elif req.codec == "png_seq":
            seq_out = job.job_dir / "seq_out"
            if seq_out.exists():
                shutil.rmtree(seq_out, ignore_errors=True)
            try:
                cmd = build_ffmpeg_command(
                    source_path=audio_source_path,
                    ai_path=job.ai_path,
                    output_path=seq_out,
                    source_meta=job.source_meta,
                    ai_meta=job.ai_meta,
                    quality=req.quality,
                    codec="png_seq",
                    remux_audio=False,
                    ai_is_sequence=job.ai_is_sequence,
                )
                run_transcode(
                    cmd=cmd,
                    total_frames=job.source_meta.nb_frames,
                    on_progress=_on_progress,
                    cancel_check=lambda: job.cancel_requested,
                )
                zip_png_sequence(seq_out, output_path, job.source_meta.nb_frames)
            finally:
                shutil.rmtree(seq_out, ignore_errors=True)
        else:
            cmd = build_ffmpeg_command(
                source_path=audio_source_path,
                ai_path=job.ai_path,
                output_path=output_path,
                source_meta=job.source_meta,
                ai_meta=job.ai_meta,
                quality=req.quality,
                codec=req.codec,
                remux_audio=req.remux_audio and not job.ai_is_sequence,
                ai_is_sequence=job.ai_is_sequence,
            )
            run_transcode(
                cmd=cmd,
                total_frames=job.source_meta.nb_frames,
                on_progress=_on_progress,
                cancel_check=lambda: job.cancel_requested,
            )

        if req.codec == "png_seq":
            output_meta = VideoMetadata(
                filename=output_filename,
                duration=job.source_meta.nb_frames / job.source_meta.fps,
                r_frame_rate=job.source_meta.r_frame_rate,
                fps=job.source_meta.fps,
                fps_label=job.source_meta.fps_label,
                nb_frames=job.source_meta.nb_frames,
                width=job.ai_meta.width,
                height=job.ai_meta.height,
                video_codec="png_sequence (.zip)",
                has_audio=False,
                audio_codec=None,
                file_size_bytes=output_path.stat().st_size,
            )
        else:
            output_meta = probe_video(output_path, output_filename)
        with jobs_lock:
            job.output_path = output_path
            job.output_filename = output_filename
            job.output_meta = output_meta
            job.progress["frame"] = job.source_meta.nb_frames
            job.progress["percent"] = 100.0
            job.status = "completed"
            job.version += 1
    except Exception as exc:
        with jobs_lock:
            job.status = "cancelled" if job.cancel_requested else "error"
            job.error = str(exc)
            job.version += 1


@app.post("/api/process/{job_id}")
async def start_process(job_id: str, req: ProcessRequest):
    with jobs_lock:
        job = jobs.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Session introuvable ou expirée.")
        if job.status == "processing":
            raise HTTPException(status_code=409, detail="Un traitement est déjà en cours pour cette session.")
        if req.quality not in QUALITY_PRESETS:
            raise HTTPException(status_code=400, detail="Qualité Optical Flow invalide.")
        if req.quality == "rife" and not get_rife_status()["available"]:
            raise HTTPException(
                status_code=400,
                detail=(
                    "rife-ncnn-vulkan non installé. Placez le binaire dans "
                    "tools/rife-ncnn-vulkan/ ou ajoutez-le au PATH (voir README.md)."
                ),
            )
        if req.codec not in ("h264", "prores", "png_seq"):
            raise HTTPException(status_code=400, detail="Format de sortie invalide.")

        _apply_fps_overrides(job, source_fps=req.source_fps, target_fps=req.target_fps)

        job.status = "processing"
        job.error = None
        job.cancel_requested = False
        job.output_path = None
        job.output_filename = None
        job.output_meta = None
        job.progress = {
            "frame": 0,
            "total_frames": job.source_meta.nb_frames,
            "percent": 0.0,
            "fps": 0.0,
            "speed": "N/A",
            "eta_seconds": None,
        }
        job.version += 1

    thread = threading.Thread(target=_worker_transcode, args=(job, req), daemon=True)
    thread.start()
    return {"status": "started", "job_id": job_id}


@app.get("/api/progress/{job_id}")
async def progress_stream(job_id: str, request: Request):
    with jobs_lock:
        if job_id not in jobs:
            raise HTTPException(status_code=404, detail="Session introuvable.")

    async def event_generator():
        last_version = -1
        while True:
            if await request.is_disconnected():
                break

            with jobs_lock:
                job = jobs.get(job_id)
                if not job:
                    payload = {"status": "deleted", "error": "Session nettoyée."}
                    yield f"data: {json.dumps(payload)}\n\n"
                    break
                current_version = job.version
                payload = {
                    "status": job.status,
                    "progress": job.progress,
                    "output_filename": job.output_filename,
                    "output_meta": job.output_meta.to_dict() if job.output_meta else None,
                    "error": job.error,
                }

            if current_version != last_version:
                last_version = current_version
                yield f"data: {json.dumps(payload)}\n\n"
                if payload["status"] in ("completed", "error", "cancelled"):
                    break

            await asyncio.sleep(0.2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/download/{job_id}")
async def download_result(
    job_id: str,
    background_tasks: BackgroundTasks,
    auto_cleanup: bool = Query(default=True),
):
    with jobs_lock:
        job = jobs.get(job_id)
        if not job or job.status != "completed" or not job.output_path or not job.output_path.exists():
            raise HTTPException(status_code=404, detail="Fichier final non disponible.")
        output_path = job.output_path
        output_filename = job.output_filename or output_path.name

    ext = output_path.suffix.lower()
    if ext == ".zip":
        media_type = "application/zip"
    elif ext == ".mov":
        media_type = "video/quicktime"
    else:
        media_type = "video/mp4"
    if auto_cleanup:
        background_tasks.add_task(_cleanup_job_dir, job_id)

    return FileResponse(
        path=str(output_path),
        filename=output_filename,
        media_type=media_type,
    )


@app.delete("/api/cleanup/{job_id}")
async def cleanup_job(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
        if job and job.status == "processing":
            job.cancel_requested = True
    removed = _cleanup_job_dir(job_id)
    return JSONResponse({"cleaned": removed, "job_id": job_id})


@app.post("/api/cleanup-all")
async def cleanup_all():
    count = _cleanup_all_jobs()
    return JSONResponse({"cleaned_count": count})
