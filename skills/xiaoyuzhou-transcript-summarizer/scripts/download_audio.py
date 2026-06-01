import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

add_src_to_path()

from xyz_skill.errors import SkillError
from xyz_skill.audio_downloader import download_audio


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio_url")
    parser.add_argument("--output-stem", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(download_audio(args.audio_url, args.output_stem))
    except SkillError as exc:
        print(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
