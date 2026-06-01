from pathlib import Path
from typing import Optional

from pydantic import BaseModel


class EpisodeMetadata(BaseModel):
    source_url: str
    audio_url: str
    title: Optional[str] = None
    podcast: Optional[str] = None
    published_at: Optional[str] = None
    duration_seconds: Optional[int] = None


class AudioChunk(BaseModel):
    index: int
    path: Path
    start_seconds: int
    end_seconds: int


class PipelineResult(BaseModel):
    task_dir: Path
    metadata_path: Path
    audio_path: Path
    chunks: list[AudioChunk]
    full_transcript_path: Path
    summary_path: Optional[Path] = None
