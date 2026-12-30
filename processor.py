from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import time
import zipfile
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path
from typing import Callable, Optional

BASE_DIR = Path(__file__).resolve().parent
RIFE_MODEL_PREFERENCE = ("rife-v4.6", "rife-v4", "rife-HD", "rife-UHD", "rife-v3.1", "rife-v2.3")
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}


class FFmpegNotFoundError(RuntimeError):
    """Raised when ffmpeg or ffprobe is missing from PATH."""


@dataclass
class VideoMetadata:
    filename: str
    duration: float
    r_frame_rate: str
    fps: float
    fps_label: str
    nb_frames: int
    width: int
    height: int
    video_codec: str
    has_audio: bool
    audio_codec: Optional[str]
    file_size_bytes: int
    color_space: Optional[str] = None
    color_transfer: Optional[str] = None
    color_primaries: Optional[str] = None
    color_range: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


QUALITY_PRESETS: dict[str, dict[str, str]] = {
    "blend": {
        "label": "Blend (sans warping)",
        "engine": "ffmpeg",
        "params": "mi_mode=blend:scd=fdiff:scd_threshold=10",
        "description": "blend / scd=fdiff (naturel sur le motion blur)",
    },
    "fast": {
        "label": "Rapide",
        "engine": "ffmpeg",
        "params": "mi_mode=mci:mc_mode=obmc:me_mode=bidir:me=epzs:mb_size=16:search_param=16:vsbmc=0:scd=fdiff:scd_threshold=10",
        "description": "mci / obmc / epzs / mb16 / scd",
    },
    "balanced": {
        "label": "Équilibré",
        "engine": "ffmpeg",
        "params": "mi_mode=mci:mc_mode=aobmc:me_mode=bidir:me=umh:mb_size=16:search_param=32:vsbmc=1:scd=fdiff:scd_threshold=10",
        "description": "mci / aobmc / umh / mb16 / sp32 / vsbmc / scd",
    },
    "high": {
        "label": "Haute qualité (mb16)",
        "engine": "ffmpeg",
        "params": "mi_mode=mci:mc_mode=aobmc:me_mode=bidir:me=esa:mb_size=16:search_param=64:vsbmc=1:scd=fdiff:scd_threshold=10",
        "description": "mci / aobmc / esa / mb16 / sp64 / vsbmc / scd",
    },
    "rife": {
        "label": "IA Légère (RIFE Vulkan)",
        "engine": "rife",
        "params": "",
        "description": "rife-ncnn-vulkan (GPU, sans PyTorch/CUDA)",
    },
}

MP4_COPY_AUDIO_CODECS = {"aac", "mp3", "ac3", "eac3", "alac", "opus"}
MOV_COPY_AUDIO_CODECS = {
    "aac",
    "alac",
    "mp3",
    "pcm_s16le",
    "pcm_s24le",
    "pcm_s16be",
    "pcm_s24be",
    "pcm_f32le",
    "pcm_s32le",
}


def check_ffmpeg_tools() -> dict[str, str]:
    """Verify ffmpeg and ffprobe are available in PATH and return their paths & versions."""
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")

    missing = []
    if not ffmpeg_path:
        missing.append("ffmpeg")
    if not ffprobe_path:
        missing.append("ffprobe")

    if missing:
        tools_str = " et ".join(missing)
        raise FFmpegNotFoundError(
            f"Outil(s) introuvable(s) dans le PATH : {tools_str}.\n"
            "Installez FFmpeg avant de lancer l'application :\n"
            "  - Windows : winget install Gyan.FFmpeg\n"
            "  - macOS   : brew install ffmpeg"
        )

    def _get_version(exe: str) -> str:
        res = subprocess.run(
            [exe, "-version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        first_line = (res.stdout or "").splitlines()[0] if res.stdout else "inconnu"
        return first_line.strip()

    return {
        "ffmpeg_path": ffmpeg_path,
        "ffprobe_path": ffprobe_path,
        "ffmpeg_version": _get_version(ffmpeg_path),
        "ffprobe_version": _get_version(ffprobe_path),
    }


def find_rife_binary() -> Optional[Path]:
    """Locate rife-ncnn-vulkan in PATH or in local tools/ directory."""
    in_path = shutil.which("rife-ncnn-vulkan")
    if in_path:
        return Path(in_path)

    exe_name = "rife-ncnn-vulkan.exe" if os.name == "nt" else "rife-ncnn-vulkan"
    candidates = [
        BASE_DIR / "tools" / "rife-ncnn-vulkan" / exe_name,
        BASE_DIR / "tools" / exe_name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def find_rife_model(rife_bin: Path) -> Optional[Path]:
    """Pick the best available RIFE model folder adjacent to the binary."""
    search_roots = [rife_bin.parent, BASE_DIR / "tools" / "rife-ncnn-vulkan"]
    for root in search_roots:
        for model_name in RIFE_MODEL_PREFERENCE:
            model_dir = root / model_name
            if model_dir.is_dir():
                return model_dir
    return None


def get_rife_status() -> dict[str, Optional[str] | bool]:
    rife_bin = find_rife_binary()
    if not rife_bin:
        return {
            "available": False,
            "path": None,
            "model": None,
        }
    model_dir = find_rife_model(rife_bin)
    return {
        "available": True,
        "path": str(rife_bin),
        "model": model_dir.name if model_dir else "default",
    }


def _format_fps_label(fps: float) -> str:
    if math.isclose(fps, round(fps), abs_tol=1e-3):
        return str(int(round(fps)))
    return f"{fps:.3f}".rstrip("0").rstrip(".")


def _clean_color_tag(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    v = str(val).strip().lower()
    if v in ("", "unknown", "unspecified", "reserved", "n/a"):
        return None
    return v


def _resolve_color_matrix(meta: VideoMetadata) -> str:
    cs = _clean_color_tag(meta.color_space)
    if cs in ("bt709", "bt470bg", "smpte170m", "smpte240m", "bt2020nc", "bt2020c"):
        return "bt2020" if cs.startswith("bt2020") else cs
    if meta.width >= 1000 or meta.height >= 700:
        return "bt709"
    return "bt601"


def _resolve_color_range(meta: VideoMetadata) -> str:
    cr = _clean_color_tag(meta.color_range)
    if cr in ("pc", "jpeg", "full"):
        return "pc"
    return "tv"


def _color_output_args(meta: VideoMetadata) -> list[str]:
    """Build explicit FFmpeg color metadata flags to avoid gamma/matrix shifts."""
    is_hd = meta.width >= 1000 or meta.height >= 700
    cs = _clean_color_tag(meta.color_space) or ("bt709" if is_hd else None)
    cp = _clean_color_tag(meta.color_primaries) or ("bt709" if is_hd else None)
    ct = _clean_color_tag(meta.color_transfer) or ("bt709" if is_hd else None)
    cr = _clean_color_tag(meta.color_range) or "tv"

    args: list[str] = []
    if cs:
        args.extend(["-colorspace", cs])
    if cp:
        args.extend(["-color_primaries", cp])
    if ct:
        args.extend(["-color_trc", ct])
    if cr:
        args.extend(["-color_range", cr])
    return args


def _count_packets_fallback(path: Path) -> Optional[int]:
    """Fallback frame count via packet counting when nb_frames is absent in metadata."""
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-count_packets",
            "-show_entries",
            "stream=nb_read_packets",
            "-of",
            "csv=p=0",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    val = (res.stdout or "").strip()
    if val.isdigit():
        return int(val)
    return None


def probe_video(path: Path, display_name: Optional[str] = None) -> VideoMetadata:
    """Analyze a video file using ffprobe and return structured metadata."""
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Erreur ffprobe sur '{path.name}' : {res.stderr.strip()}")

    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    fmt = data.get("format", {})

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video_stream:
        raise ValueError(f"Aucune piste vidéo détectée dans '{display_name or path.name}'.")

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    r_frame_rate = video_stream.get("r_frame_rate") or video_stream.get("avg_frame_rate") or "25/1"
    try:
        fps_frac = Fraction(r_frame_rate)
        fps = float(fps_frac)
    except (ValueError, ZeroDivisionError):
        fps = 25.0
        r_frame_rate = "25/1"

    # Duration: prefer video stream duration, fallback to container format duration
    duration = 0.0
    for candidate in (video_stream.get("duration"), fmt.get("duration")):
        if candidate not in (None, "", "N/A"):
            try:
                val = float(candidate)
                if val > 0:
                    duration = val
                    break
            except ValueError:
                pass

    # Frame count: prefer nb_frames, fallback to packet count, fallback to round(duration * fps)
    nb_frames: Optional[int] = None
    raw_nb_frames = video_stream.get("nb_frames")
    if raw_nb_frames not in (None, "", "N/A") and str(raw_nb_frames).isdigit():
        nb_frames = int(raw_nb_frames)

    if not nb_frames or nb_frames <= 0:
        nb_frames = _count_packets_fallback(path)

    if (not nb_frames or nb_frames <= 0) and duration > 0 and fps > 0:
        nb_frames = int(round(duration * fps))

    if not nb_frames or nb_frames <= 0:
        raise ValueError(f"Impossible de déterminer le nombre de frames pour '{display_name or path.name}'.")

    if duration <= 0 and fps > 0:
        duration = nb_frames / fps

    return VideoMetadata(
        filename=display_name or path.name,
        duration=duration,
        r_frame_rate=r_frame_rate,
        fps=fps,
        fps_label=_format_fps_label(fps),
        nb_frames=nb_frames,
        width=int(video_stream.get("width") or 0),
        height=int(video_stream.get("height") or 0),
        video_codec=str(video_stream.get("codec_name") or "unknown"),
        has_audio=audio_stream is not None,
        audio_codec=str(audio_stream.get("codec_name")) if audio_stream else None,
        file_size_bytes=path.stat().st_size,
        color_space=_clean_color_tag(video_stream.get("color_space")),
        color_transfer=_clean_color_tag(video_stream.get("color_transfer")),
        color_primaries=_clean_color_tag(video_stream.get("color_primaries")),
        color_range=_clean_color_tag(video_stream.get("color_range")),
    )


def sanitize_stem(filename: str) -> str:
    """Keep a clean, cross-platform filename stem while preserving readability."""
    stem = Path(filename).stem
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", stem).strip(" .")
    return stem or "rush_ia"


def natural_sort_key(text: str) -> list[int | str]:
    """Sort filenames naturally (frame_2.png before frame_10.png)."""
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", text)]


def _parse_fps_str(fps_str: str) -> tuple[str, float, str]:
    known = {
        "24": ("24/1", 24.0, "24"),
        "23.976": ("24000/1001", 24000 / 1001, "23.976"),
        "25": ("25/1", 25.0, "25"),
        "29.97": ("30000/1001", 30000 / 1001, "29.97"),
        "30": ("30/1", 30.0, "30"),
        "50": ("50/1", 50.0, "50"),
        "59.94": ("60000/1001", 60000 / 1001, "59.94"),
        "60": ("60/1", 60.0, "60"),
    }
    key = (fps_str or "25").strip()
    if key in known:
        return known[key]
    frac = Fraction(key).limit_denominator(1001)
    fps = float(frac)
    if fps <= 0 or fps > 240:
        raise ValueError(f"FPS invalide : {fps_str}")
    return f"{frac.numerator}/{frac.denominator}", fps, _format_fps_label(fps)


def extract_zip_images(zip_path: Path, dest_dir: Path) -> list[Path]:
    """Extract image files from a ZIP archive safely and return them sorted naturally."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        members = [
            m for m in zf.infolist()
            if not m.is_dir()
            and "__MACOSX" not in m.filename
            and not Path(m.filename).name.startswith(".")
            and Path(m.filename).suffix.lower() in IMAGE_EXTENSIONS
        ]
        members.sort(key=lambda m: natural_sort_key(m.filename))
        for idx, member in enumerate(members, start=1):
            ext = Path(member.filename).suffix.lower()
            out_path = dest_dir / f"raw_{idx:08d}{ext}"
            with zf.open(member, "r") as src, out_path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(out_path)
    if not extracted:
        raise ValueError("Aucune image valide détectée dans l'archive ZIP.")
    return extracted


def prepare_image_sequence(
    image_paths: list[Path],
    seq_dir: Path,
    source_fps: str,
    display_name: str,
) -> tuple[Path, VideoMetadata]:
    """Normalize an ordered list of images into seq_dir/%08d.png and return its VideoMetadata."""
    if not image_paths:
        raise ValueError("Aucune image fournie pour la suite d'images.")
    seq_dir.mkdir(parents=True, exist_ok=True)
    r_frame_rate, fps, fps_label = _parse_fps_str(source_fps)

    exts = {p.suffix.lower() for p in image_paths}
    all_png = exts == {".png"}
    total_bytes = 0
    for idx, src in enumerate(image_paths, start=1):
        dst = seq_dir / f"{idx:08d}.png"
        total_bytes += src.stat().st_size
        if all_png:
            shutil.copy2(src, dst)
        else:
            conv = subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), str(dst)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if conv.returncode != 0:
                raise RuntimeError(f"Conversion PNG échouée sur '{src.name}' : {conv.stderr.strip()}")

    first_meta = probe_video(seq_dir / "00000001.png", display_name)
    nb_frames = len(image_paths)
    duration = nb_frames / fps

    meta = VideoMetadata(
        filename=display_name,
        duration=duration,
        r_frame_rate=r_frame_rate,
        fps=fps,
        fps_label=fps_label,
        nb_frames=nb_frames,
        width=first_meta.width,
        height=first_meta.height,
        video_codec="png_sequence",
        has_audio=False,
        audio_codec=None,
        file_size_bytes=total_bytes,
        color_space=first_meta.color_space or ("bt709" if (first_meta.width >= 1000 or first_meta.height >= 700) else None),
        color_transfer=first_meta.color_transfer or ("bt709" if (first_meta.width >= 1000 or first_meta.height >= 700) else None),
        color_primaries=first_meta.color_primaries or ("bt709" if (first_meta.width >= 1000 or first_meta.height >= 700) else None),
        color_range="pc",
    )
    return seq_dir, meta


def zip_png_sequence(png_dir: Path, output_zip: Path, target_frames: int) -> int:
    """Ensure exact frame count and package %08d.png files into a ZIP archive."""
    generated = sorted(p for p in png_dir.iterdir() if p.suffix.lower() == ".png")
    if not generated:
        raise RuntimeError("Aucune image PNG générée pour l'archive de sortie.")

    selected = generated[:target_frames]
    while len(selected) < target_frames:
        selected.append(selected[-1])

    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_STORED) as zf:
        for idx, frame_path in enumerate(selected, start=1):
            zf.write(frame_path, arcname=f"frame_{idx:08d}.png")
    return len(selected)


def build_output_filename(ai_filename: str, source_meta: VideoMetadata, codec: str) -> str:
    fps_tag = source_meta.fps_label.replace(".", "p")
    stem = sanitize_stem(ai_filename)
    if codec == "png_seq":
        return f"{stem}_synced_{fps_tag}fps_png.zip"
    ext = "mov" if codec == "prores" else "mp4"
    return f"{stem}_synced_{fps_tag}fps.{ext}"


def build_ffmpeg_command(
    source_path: Path,
    ai_path: Path,
    output_path: Path,
    source_meta: VideoMetadata,
    ai_meta: VideoMetadata,
    quality: str = "balanced",
    codec: str = "h264",
    remux_audio: bool = True,
    ai_is_sequence: bool = False,
) -> list[str]:
    """Construct the ffmpeg command for optical-flow resynchronization and optional audio remux."""
    if quality not in QUALITY_PRESETS:
        raise ValueError(f"Qualité invalide : {quality}")
    if codec not in ("h264", "prores", "png_seq"):
        raise ValueError(f"Codec invalide : {codec}")

    pts_factor = source_meta.duration / ai_meta.duration
    preset_params = QUALITY_PRESETS[quality]["params"]

    vf_chain = (
        f"setpts={pts_factor:.10f}*PTS,"
        f"minterpolate=fps={source_meta.r_frame_rate}:{preset_params},"
        "tpad=stop_mode=clone:stop_duration=0.5"
    )

    cmd: list[str] = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-progress",
        "pipe:1",
        "-nostats",
    ]
    if ai_is_sequence:
        cmd.extend(["-framerate", ai_meta.r_frame_rate, "-start_number", "1", "-i", str(ai_path / "%08d.png")])
    else:
        cmd.extend(["-i", str(ai_path)])

    use_audio = remux_audio and source_meta.has_audio and codec != "png_seq"
    if use_audio:
        cmd.extend(["-i", str(source_path)])

    cmd.extend(["-map", "0:v:0"])
    if use_audio:
        cmd.extend(["-map", "1:a:0"])

    cmd.extend([
        "-vf",
        vf_chain,
        "-r",
        source_meta.r_frame_rate,
        "-frames:v",
        str(source_meta.nb_frames),
    ])

    if codec == "png_seq":
        output_path.mkdir(parents=True, exist_ok=True)
        cmd.extend(["-vsync", "cfr", str(output_path / "%08d.png")])
        return cmd

    cmd.extend(_color_output_args(ai_meta))

    if codec == "prores":
        cmd.extend([
            "-c:v",
            "prores_ks",
            "-profile:v",
            "3",
            "-vendor",
            "apl0",
            "-pix_fmt",
            "yuv422p10le",
        ])
    else:
        cmd.extend([
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
        ])

    if use_audio:
        src_audio = (source_meta.audio_codec or "").lower()
        if codec == "prores":
            if src_audio in MOV_COPY_AUDIO_CODECS:
                cmd.extend(["-c:a", "copy"])
            else:
                cmd.extend(["-c:a", "pcm_s24le"])
        else:
            if src_audio in MP4_COPY_AUDIO_CODECS:
                cmd.extend(["-c:a", "copy"])
            else:
                cmd.extend(["-c:a", "aac", "-b:a", "320k"])
    else:
        cmd.append("-an")

    cmd.append(str(output_path))
    return cmd


def run_transcode(
    cmd: list[str],
    total_frames: int,
    on_progress: Callable[[dict], None],
    cancel_check: Optional[Callable[[], bool]] = None,
) -> None:
    """Execute ffmpeg and stream parsed progress updates via on_progress callback."""
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    block: dict[str, str] = {}
    assert process.stdout is not None
    assert process.stderr is not None

    try:
        for raw_line in process.stdout:
            if cancel_check and cancel_check():
                process.terminate()
                process.wait(timeout=5)
                raise RuntimeError("Traitement annulé par l'utilisateur.")

            line = raw_line.strip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            block[key.strip()] = value.strip()

            if key.strip() == "progress":
                frame_str = block.get("frame", "0")
                current_frame = int(frame_str) if frame_str.isdigit() else 0
                fps_str = block.get("fps", "0")
                try:
                    proc_fps = float(fps_str)
                except ValueError:
                    proc_fps = 0.0

                speed = block.get("speed", "N/A")
                if total_frames > 0:
                    percent = min(99.5, (current_frame / total_frames) * 100.0)
                    if value.strip() == "end":
                        percent = 100.0
                else:
                    percent = 100.0 if value.strip() == "end" else 0.0

                eta_seconds: Optional[float] = None
                if proc_fps > 0 and total_frames > current_frame:
                    eta_seconds = (total_frames - current_frame) / proc_fps

                on_progress(
                    {
                        "frame": current_frame,
                        "total_frames": total_frames,
                        "percent": round(percent, 1),
                        "fps": round(proc_fps, 2),
                        "speed": speed,
                        "eta_seconds": round(eta_seconds, 1) if eta_seconds is not None else None,
                    }
                )
                block.clear()
    finally:
        stderr_output = process.stderr.read()
        retcode = process.wait()

    if retcode != 0:
        err_msg = stderr_output.strip() or f"FFmpeg a quitté avec le code {retcode}"
        raise RuntimeError(err_msg)


def _append_codec_and_audio_args(
    cmd: list[str],
    source_meta: VideoMetadata,
    codec: str,
    use_audio: bool,
) -> None:
    if codec == "prores":
        cmd.extend([
            "-c:v",
            "prores_ks",
            "-profile:v",
            "3",
            "-vendor",
            "apl0",
            "-pix_fmt",
            "yuv422p10le",
        ])
    else:
        cmd.extend([
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
        ])

    if use_audio:
        src_audio = (source_meta.audio_codec or "").lower()
        if codec == "prores":
            if src_audio in MOV_COPY_AUDIO_CODECS:
                cmd.extend(["-c:a", "copy"])
            else:
                cmd.extend(["-c:a", "pcm_s24le"])
        else:
            if src_audio in MP4_COPY_AUDIO_CODECS:
                cmd.extend(["-c:a", "copy"])
            else:
                cmd.extend(["-c:a", "aac", "-b:a", "320k"])
    else:
        cmd.append("-an")


def run_rife_transcode(
    source_path: Path,
    ai_path: Path,
    output_path: Path,
    job_dir: Path,
    source_meta: VideoMetadata,
    ai_meta: VideoMetadata,
    codec: str = "h264",
    remux_audio: bool = True,
    on_progress: Optional[Callable[[dict], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
    ai_is_sequence: bool = False,
) -> None:
    """Interpolate frames with rife-ncnn-vulkan (GPU/Vulkan) then encode with FFmpeg or zip PNGs."""
    if codec not in ("h264", "prores", "png_seq"):
        raise ValueError(f"Codec invalide : {codec}")

    rife_bin = find_rife_binary()
    if not rife_bin:
        raise RuntimeError(
            "rife-ncnn-vulkan est introuvable.\n"
            "Placez le binaire dans tools/rife-ncnn-vulkan/ ou ajoutez-le au PATH."
        )

    model_dir = find_rife_model(rife_bin)
    target_frames = source_meta.nb_frames
    in_dir = ai_path if ai_is_sequence else (job_dir / "rife_in")
    out_dir = job_dir / "rife_out"
    if not ai_is_sequence:
        in_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    def _emit(frame: int, percent: float, fps: float = 0.0, speed: str = "N/A", eta: Optional[float] = None) -> None:
        if on_progress:
            on_progress(
                {
                    "frame": frame,
                    "total_frames": target_frames,
                    "percent": round(min(100.0, max(0.0, percent)), 1),
                    "fps": round(fps, 2),
                    "speed": speed,
                    "eta_seconds": round(eta, 1) if eta is not None else None,
                }
            )

    try:
        matrix = _resolve_color_matrix(ai_meta)
        color_range = _resolve_color_range(ai_meta)

        if not ai_is_sequence:
            # 1) Extract AI frames to PNG preserving exact YUV color matrix & range
            extract_vf = (
                f"scale=in_color_matrix={matrix}:in_range={color_range}:out_range=full:"
                "flags=accurate_rnd+full_chroma_int,format=rgb24"
            )
            extract_cmd = [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(ai_path),
                "-vf",
                extract_vf,
                str(in_dir / "%08d.png"),
            ]
            _emit(0, 2.0, speed="extract")
            extract_res = subprocess.run(
                extract_cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if extract_res.returncode != 0:
                raise RuntimeError(f"Extraction PNG échouée : {extract_res.stderr.strip()}")
            if cancel_check and cancel_check():
                raise RuntimeError("Traitement annulé par l'utilisateur.")

        _emit(0, 12.0, speed="rife")

        # 2) Run RIFE interpolation with target frame count (-n)
        rife_cmd = [
            str(rife_bin),
            "-i",
            str(in_dir),
            "-o",
            str(out_dir),
            "-n",
            str(target_frames),
        ]
        if model_dir:
            rife_cmd.extend(["-m", str(model_dir)])

        t0 = time.monotonic()
        proc = subprocess.Popen(
            rife_cmd,
            cwd=str(rife_bin.parent),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        try:
            while proc.poll() is None:
                if cancel_check and cancel_check():
                    proc.terminate()
                    proc.wait(timeout=5)
                    raise RuntimeError("Traitement annulé par l'utilisateur.")
                done = sum(1 for p in out_dir.iterdir() if p.suffix.lower() == ".png")
                elapsed = max(0.001, time.monotonic() - t0)
                cur_fps = done / elapsed
                eta = (target_frames - done) / cur_fps if cur_fps > 0 and target_frames > done else None
                ratio = min(1.0, done / max(1, target_frames))
                _emit(done, 12.0 + ratio * 73.0, fps=cur_fps, speed="rife", eta=eta)
                time.sleep(0.25)
        finally:
            rife_stderr = proc.stderr.read() if proc.stderr else ""
            rife_ret = proc.wait()

        if rife_ret != 0:
            raise RuntimeError(f"Erreur RIFE ({rife_ret}) : {rife_stderr.strip()}")

        generated = sorted(p for p in out_dir.iterdir() if p.suffix.lower() == ".png")
        if not generated:
            raise RuntimeError("RIFE n'a généré aucune image de sortie.")

        if codec == "png_seq":
            _emit(min(len(generated), target_frames), 90.0, speed="zip")
            zip_png_sequence(out_dir, output_path, target_frames)
            _emit(target_frames, 100.0, speed="done")
            return

        _emit(min(len(generated), target_frames), 86.0, speed="encode")

        # 3) Encode interpolated PNG sequence back to target container + remux audio
        use_audio = remux_audio and source_meta.has_audio
        encode_cmd: list[str] = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-progress",
            "pipe:1",
            "-nostats",
            "-framerate",
            source_meta.r_frame_rate,
            "-start_number",
            "1",
            "-i",
            str(out_dir / "%08d.png"),
        ]
        if use_audio:
            encode_cmd.extend(["-i", str(source_path)])

        encode_cmd.extend(["-map", "0:v:0"])
        if use_audio:
            encode_cmd.extend(["-map", "1:a:0"])

        encode_vf = (
            "tpad=stop_mode=clone:stop_duration=0.5,"
            f"scale=in_range=full:out_color_matrix={matrix}:out_range={color_range}:"
            "flags=accurate_rnd+full_chroma_int"
        )
        encode_cmd.extend([
            "-vf",
            encode_vf,
            "-r",
            source_meta.r_frame_rate,
            "-frames:v",
            str(target_frames),
        ])
        encode_cmd.extend(_color_output_args(ai_meta))
        _append_codec_and_audio_args(encode_cmd, source_meta, codec, use_audio)
        encode_cmd.append(str(output_path))

        def _scale_encode_progress(p: dict) -> None:
            pct = 86.0 + (p.get("percent", 0.0) / 100.0) * 14.0
            _emit(
                p.get("frame", 0),
                pct,
                fps=p.get("fps", 0.0),
                speed="encode",
                eta=p.get("eta_seconds"),
            )

        run_transcode(
            cmd=encode_cmd,
            total_frames=target_frames,
            on_progress=_scale_encode_progress,
            cancel_check=cancel_check,
        )
    finally:
        if not ai_is_sequence:
            shutil.rmtree(in_dir, ignore_errors=True)
        shutil.rmtree(out_dir, ignore_errors=True)
