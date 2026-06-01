import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

add_src_to_path()

from xyz_skill.audio_splitter import build_chunk_plan
from xyz_skill.errors import SkillError
from xyz_skill.merge_transcripts import merge_transcripts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--transcripts-dir", type=Path, required=True)
    parser.add_argument("--output-path", type=Path, required=True)
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--chunk-minutes", type=int, default=30)
    args = parser.parse_args()
    chunks = build_chunk_plan(Path("audio.mp3"), Path("."), args.count * args.chunk_minutes * 60, args.chunk_minutes)
    try:
        print(merge_transcripts(chunks, args.transcripts_dir, args.output_path))
    except SkillError as exc:
        print(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
