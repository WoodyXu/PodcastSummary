import argparse
import json
from pathlib import Path

from _bootstrap import add_src_to_path

add_src_to_path()

from xyz_skill.errors import SkillError
from xyz_skill.page_parser import extract_episode_metadata
from xyz_skill.url_utils import fetch_episode_page


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--metadata-path", type=Path)
    args = parser.parse_args()
    try:
        metadata = extract_episode_metadata(fetch_episode_page(args.url), args.url)
    except SkillError as exc:
        print(str(exc))
        return 1
    data = metadata.model_dump()
    if args.metadata_path:
        args.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        args.metadata_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(metadata.audio_url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
