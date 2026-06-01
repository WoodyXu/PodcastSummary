import pytest

from xyz_skill.errors import InvalidEpisodeUrlError
from xyz_skill.url_utils import validate_episode_url_format


def test_valid_episode_url():
    episode = validate_episode_url_format("https://www.xiaoyuzhoufm.com/episode/abc123")
    assert episode.episode_id == "abc123"


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/episode/abc123",
        "https://www.xiaoyuzhoufm.com/",
        "not-a-url",
    ],
)
def test_invalid_episode_url(url):
    with pytest.raises(InvalidEpisodeUrlError):
        validate_episode_url_format(url)
