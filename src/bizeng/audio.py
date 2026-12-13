"""mp3 -> ogg/opus (Telegram/WhatsApp voice note format) with ffmpeg."""

import shutil
import subprocess
from pathlib import Path


class AudioError(RuntimeError):
    pass


def ffmpeg_cmd(src: Path, dst: Path, ffmpeg: str = "ffmpeg") -> list[str]:
    return [ffmpeg, "-y", "-loglevel", "error", "-i", str(src),
            "-c:a", "libopus", "-b:a", "32k", "-ac", "1", str(dst)]


def to_ogg_opus(src: Path, dst: Path | None = None, ffmpeg: str = "ffmpeg") -> Path:
    exe = shutil.which(ffmpeg)
    if exe is None:
        raise AudioError("ffmpeg not found on PATH")
    dst = dst or src.with_suffix(".ogg")
    p = subprocess.run(ffmpeg_cmd(src, dst, exe), capture_output=True, text=True)
    if p.returncode != 0 or not dst.exists():
        raise AudioError(f"ffmpeg failed: {p.stderr.strip()[:300]}")
    return dst
