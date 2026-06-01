import re
from pathlib import Path

from .errors import TranscriptMergeError
from .models import AudioChunk
from .transcription import format_time

CHUNK_RE = re.compile(r"chunk_(\d{3})\.txt$")


def transcript_index(path: Path) -> int:
    match = CHUNK_RE.search(path.name)
    if not match:
        raise TranscriptMergeError(f"无法识别分片文字稿序号：{path}")
    return int(match.group(1))


def merge_transcripts(chunks: list[AudioChunk], transcripts_dir: Path, output_path: Path) -> Path:
    parts: list[str] = ["# 完整文字稿\n"]
    for chunk in sorted(chunks, key=lambda item: item.index):
        transcript_path = transcripts_dir / f"chunk_{chunk.index:03d}.txt"
        if not transcript_path.exists():
            raise TranscriptMergeError(f"缺失分片文字稿：{transcript_path}")
        text = transcript_path.read_text(encoding="utf-8").strip()
        if not text:
            raise TranscriptMergeError(f"分片文字稿为空：{transcript_path}")
        parts.append(
            "\n".join(
                [
                    f"## Part {chunk.index + 1} / {format_time(chunk.start_seconds)} - {format_time(chunk.end_seconds)}",
                    "",
                    text,
                    "",
                ]
            )
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(parts), encoding="utf-8")
    return output_path


def sorted_transcript_paths(paths: list[Path]) -> list[Path]:
    return sorted(paths, key=transcript_index)
