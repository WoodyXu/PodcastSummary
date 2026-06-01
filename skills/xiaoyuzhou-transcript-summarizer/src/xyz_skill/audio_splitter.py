import json
import math
import shutil
import subprocess
from pathlib import Path

from .errors import FFmpegNotFoundError, SkillError
from .models import AudioChunk


def ensure_ffmpeg() -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise FFmpegNotFoundError("错误：未检测到 ffmpeg。\n请先安装 ffmpeg 后重试。\nmacOS 可使用：brew install ffmpeg")


def probe_duration_seconds(audio_path: Path) -> int:
    ensure_ffmpeg()
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise SkillError(f"无法读取音频时长：{audio_path}")
    return max(1, math.ceil(float(result.stdout.strip())))


def build_chunk_plan(audio_path: Path, output_dir: Path, duration_seconds: int, chunk_minutes: int) -> list[AudioChunk]:
    chunk_seconds = chunk_minutes * 60
    suffix = audio_path.suffix or ".mp3"
    chunks: list[AudioChunk] = []
    for index, start in enumerate(range(0, duration_seconds, chunk_seconds)):
        end = min(start + chunk_seconds, duration_seconds)
        chunks.append(
            AudioChunk(
                index=index,
                path=output_dir / f"chunk_{index:03d}{suffix}",
                start_seconds=start,
                end_seconds=end,
            )
        )
    return chunks


def split_audio(audio_path: Path, output_dir: Path, *, chunk_minutes: int = 30) -> list[AudioChunk]:
    ensure_ffmpeg()
    output_dir.mkdir(parents=True, exist_ok=True)
    duration = probe_duration_seconds(audio_path)
    chunks = build_chunk_plan(audio_path, output_dir, duration, chunk_minutes)
    for chunk in chunks:
        if chunk.path.exists() and chunk.path.stat().st_size > 0:
            continue
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(audio_path),
                "-ss",
                str(chunk.start_seconds),
                "-t",
                str(chunk.end_seconds - chunk.start_seconds),
                "-c",
                "copy",
                str(chunk.path),
            ],
            check=True,
        )
    metadata_path = output_dir / "chunks.json"
    metadata_path.write_text(json.dumps({"chunks": [chunk.model_dump(mode="json") for chunk in chunks]}, ensure_ascii=False, indent=2), encoding="utf-8")
    return chunks
