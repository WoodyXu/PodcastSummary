import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

add_src_to_path()

from xyz_skill.errors import SkillError
from xyz_skill.audio_splitter import split_audio


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio_path", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--chunk-minutes", type=int, default=30)
    args = parser.parse_args()
    try:
        chunks = split_audio(args.audio_path, args.output_dir, chunk_minutes=args.chunk_minutes)
    except SkillError as exc:
        print(str(exc))
        return 1
    for chunk in chunks:
        print(chunk.path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
