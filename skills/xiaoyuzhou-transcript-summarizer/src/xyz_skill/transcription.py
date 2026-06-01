from __future__ import annotations

import shlex
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Protocol

from .errors import TranscriptionError
from .models import AudioChunk


class Transcriber(Protocol):
    def transcribe(self, audio_path: Path) -> str:
        ...


class FasterWhisperTranscriber:
    def __init__(self, model_size: str = "medium", language: str = "zh", device: str = "auto", compute_type: str = "auto"):
        self.model_size = model_size
        self.language = language
        self.device = device
        self.compute_type = compute_type
        self._model = None

    def _load_model(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise TranscriptionError("未安装 faster-whisper，请先安装可选依赖或改用其他 transcriber。") from exc
            kwargs = {}
            if self.device != "auto":
                kwargs["device"] = self.device
            if self.compute_type != "auto":
                kwargs["compute_type"] = self.compute_type
            self._model = WhisperModel(self.model_size, **kwargs)
        return self._model

    def transcribe(self, audio_path: Path) -> str:
        model = self._load_model()
        segments, _info = model.transcribe(str(audio_path), language=self.language)
        return "\n".join(segment.text.strip() for segment in segments if segment.text.strip())


class OpenAIWhisperTranscriber:
    def __init__(self, model_size: str = "medium", language: str = "zh"):
        self.model_size = model_size
        self.language = language
        self._model = None

    def _load_model(self):
        if self._model is None:
            try:
                import whisper
            except ImportError as exc:
                raise TranscriptionError("未安装 openai-whisper，请先安装可选依赖或改用其他 transcriber。") from exc
            self._model = whisper.load_model(self.model_size)
        return self._model

    def transcribe(self, audio_path: Path) -> str:
        result = self._load_model().transcribe(str(audio_path), language=self.language)
        return result.get("text", "").strip()


class CustomCommandTranscriber:
    def __init__(self, command: str):
        if not command:
            raise TranscriptionError("custom-command provider 需要配置 custom_command。")
        self.command = command

    def transcribe(self, audio_path: Path) -> str:
        args = [part.format(audio_path=str(audio_path)) for part in shlex.split(self.command)]
        result = subprocess.run(args, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise TranscriptionError(result.stderr.strip() or "custom-command 转写失败。")
        return result.stdout.strip()


def create_transcriber(provider: str, config: dict) -> Transcriber:
    if provider == "faster-whisper":
        return FasterWhisperTranscriber(
            model_size=config.get("model_size", "medium"),
            language=config.get("language", "zh"),
            device=config.get("device", "auto"),
            compute_type=config.get("compute_type", "auto"),
        )
    if provider == "openai-whisper":
        return OpenAIWhisperTranscriber(model_size=config.get("model_size", "medium"), language=config.get("language", "zh"))
    if provider == "custom-command":
        return CustomCommandTranscriber(config.get("custom_command") or "")
    raise TranscriptionError(f"不支持的转写 provider：{provider}")


def format_time(seconds: int) -> str:
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def transcribe_chunks(
    chunks: list[AudioChunk],
    transcripts_dir: Path,
    *,
    provider: str,
    config: dict,
    workers: int = 4,
    retries: int = 2,
) -> list[Path]:
    transcripts_dir.mkdir(parents=True, exist_ok=True)

    def task(chunk: AudioChunk) -> Path:
        output_path = transcripts_dir / f"chunk_{chunk.index:03d}.txt"
        if output_path.exists() and output_path.read_text(encoding="utf-8").strip():
            return output_path
        last_error: Exception | None = None
        for _attempt in range(retries + 1):
            try:
                text = create_transcriber(provider, config).transcribe(chunk.path)
                output_path.write_text(
                    f"[{format_time(chunk.start_seconds)} - {format_time(chunk.end_seconds)}]\n\n{text.strip()}\n",
                    encoding="utf-8",
                )
                return output_path
            except Exception as exc:
                last_error = exc
        raise TranscriptionError(f"错误：第 {chunk.index} 个音频分片转写失败。") from last_error

    paths: list[Path] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        future_by_chunk = {executor.submit(task, chunk): chunk for chunk in chunks}
        for future in as_completed(future_by_chunk):
            paths.append(future.result())
    return sorted(paths)
