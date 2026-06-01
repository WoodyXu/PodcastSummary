from pathlib import Path

import pytest

from xyz_skill.errors import TranscriptMergeError
from xyz_skill.merge_transcripts import merge_transcripts, sorted_transcript_paths
from xyz_skill.models import AudioChunk


def chunks(tmp_path):
    return [
        AudioChunk(index=0, path=tmp_path / "chunk_000.mp3", start_seconds=0, end_seconds=1800),
        AudioChunk(index=1, path=tmp_path / "chunk_001.mp3", start_seconds=1800, end_seconds=3600),
    ]


def test_merge_transcripts_in_chunk_order(tmp_path):
    transcripts_dir = tmp_path / "transcripts"
    transcripts_dir.mkdir()
    (transcripts_dir / "chunk_001.txt").write_text("second", encoding="utf-8")
    (transcripts_dir / "chunk_000.txt").write_text("first", encoding="utf-8")

    output = merge_transcripts(chunks(tmp_path), transcripts_dir, transcripts_dir / "full_transcript.txt")

    text = output.read_text(encoding="utf-8")
    assert text.index("first") < text.index("second")
    assert "## Part 1 / 00:00:00 - 00:30:00" in text
    assert "## Part 2 / 00:30:00 - 01:00:00" in text


def test_merge_transcripts_fails_on_missing_chunk(tmp_path):
    transcripts_dir = tmp_path / "transcripts"
    transcripts_dir.mkdir()
    (transcripts_dir / "chunk_000.txt").write_text("first", encoding="utf-8")

    with pytest.raises(TranscriptMergeError, match="缺失分片文字稿"):
        merge_transcripts(chunks(tmp_path), transcripts_dir, transcripts_dir / "full_transcript.txt")


def test_sorted_transcript_paths_ignore_filesystem_order():
    paths = [Path("chunk_010.txt"), Path("chunk_002.txt"), Path("chunk_001.txt")]
    assert [path.name for path in sorted_transcript_paths(paths)] == ["chunk_001.txt", "chunk_002.txt", "chunk_010.txt"]
