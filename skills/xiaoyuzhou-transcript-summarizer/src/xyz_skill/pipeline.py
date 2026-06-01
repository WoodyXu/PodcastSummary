from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import yaml

from .audio_downloader import download_audio
from .audio_splitter import split_audio
from .logger import setup_logger
from .merge_transcripts import merge_transcripts
from .models import PipelineResult
from .page_parser import extract_episode_metadata
from .summarizer import summarize_transcript
from .transcription import transcribe_chunks
from .url_utils import fetch_episode_page, validate_episode_page, validate_episode_url_format


def load_config(path: Path | None) -> dict:
    if path is None:
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def infer_project_root(skill_dir: Path, cwd: Path | None = None) -> Path:
    parts = skill_dir.resolve().parts
    for index, part in enumerate(parts):
        if part == ".codex" and index + 2 < len(parts) and parts[index + 1] == "skills":
            return Path(*parts[:index])
    return (cwd or Path.cwd()).resolve()


def resolve_output_dir(output_dir: Path, project_root: Path) -> Path:
    if output_dir.is_absolute():
        return output_dir
    return project_root / output_dir


def run_pipeline(
    url: str,
    *,
    skill_dir: Path,
    output_dir: Path,
    chunk_minutes: int = 30,
    workers: int = 4,
    transcriber: str = "faster-whisper",
    summary_model: str = "agent",
    config: dict | None = None,
) -> PipelineResult:
    config = config or {}
    episode = validate_episode_url_format(url)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    project_root = infer_project_root(skill_dir)
    resolved_output_dir = resolve_output_dir(output_dir, project_root)
    task_dir = resolved_output_dir / f"{timestamp}_episode_{episode.episode_id}"
    audio_dir = task_dir / "audio"
    chunks_dir = audio_dir / "chunks"
    transcripts_dir = task_dir / "transcripts"
    audio_dir.mkdir(parents=True, exist_ok=True)
    transcripts_dir.mkdir(parents=True, exist_ok=True)
    logger = setup_logger(task_dir / "pipeline.log")

    download_cfg = config.get("download", {})
    logger.info("Validating URL...")
    html = fetch_episode_page(url, timeout=download_cfg.get("timeout_seconds", 30), user_agent=download_cfg.get("user_agent", "Mozilla/5.0"))
    validate_episode_page(html)

    logger.info("Extracting audio URL...")
    metadata = extract_episode_metadata(html, url)
    metadata_path = task_dir / "metadata.json"
    metadata_path.write_text(metadata.model_dump_json(indent=2), encoding="utf-8")
    logger.info("Audio URL found.")

    logger.info("Downloading audio...")
    audio_path = download_audio(
        metadata.audio_url,
        audio_dir / "original",
        timeout=download_cfg.get("timeout_seconds", 30),
        retries=download_cfg.get("retries", 3),
        user_agent=download_cfg.get("user_agent", "Mozilla/5.0"),
    )

    logger.info("Splitting audio into %s-minute chunks...", chunk_minutes)
    chunks = split_audio(audio_path, chunks_dir, chunk_minutes=chunk_minutes)
    (task_dir / "chunks.json").write_text(json.dumps({"chunks": [chunk.model_dump(mode="json") for chunk in chunks]}, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info("Transcribing chunks...")
    transcription_cfg = dict(config.get("transcription", {}))
    transcription_cfg["provider"] = transcriber
    transcribe_chunks(
        chunks,
        transcripts_dir,
        provider=transcriber,
        config=transcription_cfg,
        workers=workers,
    )

    logger.info("Merging transcripts...")
    full_transcript_path = merge_transcripts(chunks, transcripts_dir, transcripts_dir / "full_transcript.txt")

    logger.info("Writing summary...")
    summary_cfg = config.get("summary", {})
    prompt_path = skill_dir / summary_cfg.get("prompt_path", "prompts/summarize_takeaways.md")
    summary_path = summarize_transcript(
        full_transcript_path,
        task_dir / "summary.md",
        prompt_path=prompt_path,
        max_takeaways=summary_cfg.get("max_takeaways", 6),
        model=summary_model,
    )
    return PipelineResult(
        task_dir=task_dir,
        metadata_path=metadata_path,
        audio_path=audio_path,
        chunks=chunks,
        full_transcript_path=full_transcript_path,
        summary_path=summary_path,
    )
