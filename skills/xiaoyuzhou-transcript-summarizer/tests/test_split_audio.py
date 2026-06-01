from pathlib import Path

from xyz_skill.audio_splitter import build_chunk_plan


def test_short_audio_has_one_chunk(tmp_path):
    chunks = build_chunk_plan(Path("original.mp3"), tmp_path, duration_seconds=120, chunk_minutes=30)
    assert len(chunks) == 1
    assert chunks[0].path.name == "chunk_000.mp3"
    assert chunks[0].start_seconds == 0
    assert chunks[0].end_seconds == 120


def test_long_audio_has_ordered_chunks(tmp_path):
    chunks = build_chunk_plan(Path("original.mp3"), tmp_path, duration_seconds=3700, chunk_minutes=30)
    assert [chunk.path.name for chunk in chunks] == ["chunk_000.mp3", "chunk_001.mp3", "chunk_002.mp3"]
    assert [(chunk.start_seconds, chunk.end_seconds) for chunk in chunks] == [(0, 1800), (1800, 3600), (3600, 3700)]
