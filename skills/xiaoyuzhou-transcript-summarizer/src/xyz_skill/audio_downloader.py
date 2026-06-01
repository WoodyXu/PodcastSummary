from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

import requests
from tqdm import tqdm

from .errors import DownloadError
from .page_parser import AUDIO_CONTENT_TYPES

EXT_BY_CONTENT_TYPE = {
    "audio/mpeg": ".mp3",
    "audio/mp4": ".m4a",
    "audio/aac": ".aac",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/ogg": ".ogg",
    "audio/opus": ".opus",
    "application/octet-stream": ".mp3",
}


def extension_from_url_or_type(url: str, content_type: str | None) -> str:
    suffix = Path(urlparse(url).path).suffix.lower()
    if suffix:
        return suffix
    normalized = (content_type or "").split(";")[0].strip().lower()
    return EXT_BY_CONTENT_TYPE.get(normalized, ".mp3")


def download_audio(
    url: str,
    output_stem: Path,
    *,
    timeout: int = 30,
    retries: int = 3,
    user_agent: str = "Mozilla/5.0",
) -> Path:
    headers = {"User-Agent": user_agent}
    try:
        head = requests.head(url, allow_redirects=True, timeout=timeout, headers=headers)
    except requests.RequestException:
        head = None
    content_type = head.headers.get("Content-Type") if head is not None else None
    total_size = int(head.headers.get("Content-Length", "0")) if head is not None else 0
    if content_type and content_type.split(";")[0].strip().lower() not in AUDIO_CONTENT_TYPES:
        raise DownloadError("错误：音频文件下载失败。\n可能原因：音频链接过期、服务器拒绝访问、网络中断。")

    output_path = output_stem.with_suffix(extension_from_url_or_type(url, content_type))
    if output_path.exists() and total_size and output_path.stat().st_size == total_size:
        return output_path

    for attempt in range(1, retries + 1):
        existing = output_path.stat().st_size if output_path.exists() else 0
        request_headers = dict(headers)
        mode = "wb"
        if existing and total_size and existing < total_size:
            request_headers["Range"] = f"bytes={existing}-"
            mode = "ab"
        try:
            with requests.get(url, stream=True, timeout=timeout, headers=request_headers) as response:
                response.raise_for_status()
                expected = total_size or int(response.headers.get("Content-Length", "0"))
                progress = tqdm(
                    total=expected,
                    initial=existing if mode == "ab" and total_size else 0,
                    unit="B",
                    unit_scale=True,
                    desc=output_path.name,
                )
                with output_path.open(mode + "") as file_obj:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            file_obj.write(chunk)
                            progress.update(len(chunk))
                progress.close()
            if total_size and output_path.stat().st_size < total_size:
                raise DownloadError("downloaded file is smaller than expected")
            return output_path
        except (requests.RequestException, DownloadError) as exc:
            if attempt == retries:
                raise DownloadError(
                    "错误：音频文件下载失败。\n可能原因：音频链接过期、服务器拒绝访问、网络中断。"
                ) from exc
    raise DownloadError("错误：音频文件下载失败。\n可能原因：音频链接过期、服务器拒绝访问、网络中断。")
