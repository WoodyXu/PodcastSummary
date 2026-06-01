import argparse

from _bootstrap import add_src_to_path

add_src_to_path()

from xyz_skill.errors import SkillError
from xyz_skill.url_utils import validate_episode_url_format


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    args = parser.parse_args()
    try:
        episode = validate_episode_url_format(args.url)
    except SkillError as exc:
        print(str(exc))
        return 1
    print(episode.episode_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
