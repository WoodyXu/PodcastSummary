from pathlib import Path

import pytest

from xyz_skill.errors import AudioUrlExtractionError
from xyz_skill.page_parser import choose_audio_url, extract_episode_metadata


FIXTURE = Path(__file__).parent / "fixtures" / "sample_episode_page.html"


def test_extract_audio_url_from_next_data():
    metadata = extract_episode_metadata(
        FIXTURE.read_text(encoding="utf-8"),
        "https://www.xiaoyuzhoufm.com/episode/abc123",
        check_headers=False,
    )
    assert metadata.audio_url == "https://media.example.com/audio/sample-episode.mp3"
    assert metadata.title == "示例单集"


def test_extract_audio_url_fails_clearly_when_structure_changes():
    with pytest.raises(AudioUrlExtractionError, match="未能从页面中解析出音频文件链接"):
        extract_episode_metadata("<html><body>no audio</body></html>", "https://www.xiaoyuzhoufm.com/episode/abc123", check_headers=False)


def test_choose_audio_candidate_over_non_audio():
    url = choose_audio_url(
        [
            "https://example.com/image.png",
            "https://cdn.example.com/episode.m4a",
            "https://cdn.example.com/other.mp3",
        ],
        check_headers=False,
    )
    assert url == "https://cdn.example.com/episode.m4a"
