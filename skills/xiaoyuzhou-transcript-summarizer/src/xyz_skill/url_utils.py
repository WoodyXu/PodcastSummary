from dataclasses import dataclass
from urllib.parse import urlparse

import requests

from .errors import InvalidEpisodeUrlError, PageAccessError

VALID_HOSTS = {"xiaoyuzhoufm.com", "www.xiaoyuzhoufm.com"}
INVALID_URL_MESSAGE = (
    "错误：该链接不是有效的小宇宙播客单集链接。\n"
    "请提供形如 https://www.xiaoyuzhoufm.com/episode/... 的链接。"
)


@dataclass(frozen=True)
class EpisodeUrl:
    url: str
    episode_id: str


def validate_episode_url_format(url: str) -> EpisodeUrl:
    parsed = urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.netloc not in VALID_HOSTS
        or len(parts) != 2
        or parts[0] != "episode"
        or not parts[1]
    ):
        raise InvalidEpisodeUrlError(INVALID_URL_MESSAGE)
    return EpisodeUrl(url=url, episode_id=parts[1])


def fetch_episode_page(url: str, timeout: int = 30, user_agent: str = "Mozilla/5.0") -> str:
    headers = {"User-Agent": user_agent}
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
    except requests.RequestException as exc:
        raise PageAccessError("错误：无法访问该小宇宙页面。\n可能原因：网络不可用、页面不存在、链接已失效。") from exc
    if response.status_code != 200:
        raise PageAccessError("错误：无法访问该小宇宙页面。\n可能原因：网络不可用、页面不存在、链接已失效。")
    return response.text


def validate_episode_page(html: str) -> None:
    markers = ("__NEXT_DATA__", "xiaoyuzhou", "小宇宙", "episode")
    if not html or not any(marker in html for marker in markers):
        raise InvalidEpisodeUrlError(INVALID_URL_MESSAGE)
