import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

add_src_to_path()

from xyz_skill.errors import SkillError
from xyz_skill.models import AudioChunk
from xyz_skill.transcription import transcribe_chunks


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("chunk_paths", nargs="+", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--provider", default="faster-whisper")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    chunks = [
        AudioChunk(index=index, path=path, start_seconds=index * 1800, end_seconds=(index + 1) * 1800)
        for index, path in enumerate(args.chunk_paths)
    ]
    try:
        paths = transcribe_chunks(chunks, args.output_dir, provider=args.provider, config={"provider": args.provider}, workers=args.workers)
    except SkillError as exc:
        print(str(exc))
        return 1
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
