from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from .errors import AudioUrlExtractionError
from .models import EpisodeMetadata

AUDIO_EXTENSIONS = {".mp3", ".m4a", ".aac", ".wav", ".ogg", ".opus"}
AUDIO_CONTENT_TYPES = {
    "audio/mpeg",
    "audio/mp4",
    "audio/aac",
    "audio/wav",
    "audio/x-wav",
    "audio/ogg",
    "audio/opus",
    "application/octet-stream",
}
AUDIO_KEY_HINTS = {"media", "audio", "enclosure", "audioUrl", "audio_url", "url"}
URL_RE = re.compile(r"https?://[^\"'\\<>\s]+")


@dataclass
class ParsedEpisode:
    metadata: EpisodeMetadata
    candidates: list[str]


def extract_episode_metadata(
    html: str,
    source_url: str,
    *,
    check_headers: bool = True,
    timeout: int = 10,
) -> EpisodeMetadata:
    parsed = parse_episode_page(html, source_url, check_headers=check_headers, timeout=timeout)
    return parsed.metadata


def parse_episode_page(
    html: str,
    source_url: str,
    *,
    check_headers: bool = True,
    timeout: int = 10,
) -> ParsedEpisode:
    objects = _extract_json_objects(html)
    candidates: list[str] = []
    for obj in objects:
        candidates.extend(_collect_audio_candidates(obj))
    candidates.extend(_extract_audio_like_urls_from_text(html))
    candidates = _dedupe(candidates)

    audio_url = choose_audio_url(candidates, check_headers=check_headers, timeout=timeout)
    if not audio_url:
        raise AudioUrlExtractionError(
            "错误：未能从页面中解析出音频文件链接。\n"
            "请检查该页面是否为公开的小宇宙单集页面，或页面结构是否已变化。"
        )

    metadata_obj = _first_mapping_with_audio(objects)
    return ParsedEpisode(
        metadata=EpisodeMetadata(
            source_url=source_url,
            audio_url=audio_url,
            title=_first_string(metadata_obj, ("title", "name", "episodeTitle")),
            podcast=_first_string(metadata_obj, ("podcast", "podcastTitle", "podcastName", "showTitle")),
            published_at=_first_string(metadata_obj, ("published_at", "publishedAt", "pubDate", "datePublished")),
            duration_seconds=_first_int(metadata_obj, ("duration_seconds", "duration", "durationSeconds")),
        ),
        candidates=candidates,
    )


def choose_audio_url(candidates: list[str], *, check_headers: bool = True, timeout: int = 10) -> str | None:
    for candidate in candidates:
        if is_audio_url(candidate, check_headers=False):
            return candidate
    if check_headers:
        for candidate in candidates:
            if is_audio_url(candidate, check_headers=True, timeout=timeout):
                return candidate
    return None


def is_audio_url(url: str, *, check_headers: bool = True, timeout: int = 10) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False
    path = parsed.path.lower()
    if any(path.endswith(ext) for ext in AUDIO_EXTENSIONS):
        return True
    if not check_headers:
        return False
    try:
        response = requests.head(url, allow_redirects=True, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
    except requests.RequestException:
        return False
    content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
    return response.status_code < 400 and content_type in AUDIO_CONTENT_TYPES


def _extract_json_objects(html: str) -> list[Any]:
    soup = BeautifulSoup(html, "lxml")
    objects: list[Any] = []
    for script in soup.find_all("script"):
        script_id = script.get("id")
        script_type = script.get("type", "")
        text = script.string or script.get_text(strip=True)
        if not text:
            continue
        if script_id == "__NEXT_DATA__" or "json" in script_type:
            try:
                objects.append(json.loads(text))
            except json.JSONDecodeError:
                continue
    return objects


def _collect_audio_candidates(value: Any, parent_key: str = "") -> list[str]:
    candidates: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(child, str) and child.startswith(("http://", "https://")):
                if _is_audio_key(key) or _is_audio_key(parent_key) or is_audio_url(child, check_headers=False):
                    candidates.append(child)
            candidates.extend(_collect_audio_candidates(child, str(key)))
    elif isinstance(value, list):
        for child in value:
            candidates.extend(_collect_audio_candidates(child, parent_key))
    elif isinstance(value, str) and value.startswith(("http://", "https://")) and is_audio_url(value, check_headers=False):
        candidates.append(value)
    return candidates


def _extract_audio_like_urls_from_text(text: str) -> list[str]:
    urls = [url.rstrip(").,;") for url in URL_RE.findall(text)]
    return [url for url in urls if is_audio_url(url, check_headers=False)]


def _is_audio_key(key: str) -> bool:
    lowered = key.lower()
    return any(hint.lower() in lowered for hint in AUDIO_KEY_HINTS)


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _first_mapping_with_audio(objects: list[Any]) -> dict[str, Any]:
    best: dict[str, Any] = {}
    stack = list(objects)
    while stack:
        value = stack.pop()
        if isinstance(value, dict):
            if any(_is_audio_key(str(key)) for key in value):
                return value
            best = best or value
            stack.extend(value.values())
        elif isinstance(value, list):
            stack.extend(value)
    return best


def _first_string(mapping: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = mapping.get(key)
        if isinstance(value, str) and value:
            return value
        if isinstance(value, dict):
            nested = _first_string(value, ("title", "name"))
            if nested:
                return nested
    return None


def _first_int(mapping: dict[str, Any], keys: tuple[str, ...]) -> int | None:
    for key in keys:
        value = mapping.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None
