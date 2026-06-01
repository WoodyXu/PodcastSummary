class SkillError(RuntimeError):
    """Base class for user-facing pipeline errors."""


class InvalidEpisodeUrlError(SkillError):
    pass


class PageAccessError(SkillError):
    pass


class AudioUrlExtractionError(SkillError):
    pass


class DownloadError(SkillError):
    pass


class FFmpegNotFoundError(SkillError):
    pass


class TranscriptionError(SkillError):
    pass


class TranscriptMergeError(SkillError):
    pass
