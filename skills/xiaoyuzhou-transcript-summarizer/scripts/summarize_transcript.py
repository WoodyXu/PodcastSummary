import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

SKILL_DIR = add_src_to_path()

from xyz_skill.summarizer import summarize_transcript


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("transcript_path", type=Path)
    parser.add_argument("--summary-path", type=Path, required=True)
    parser.add_argument("--prompt-path", type=Path, default=SKILL_DIR / "prompts" / "summarize_takeaways.md")
    parser.add_argument("--summary-model", default="heuristic", choices=["heuristic", "agent"])
    parser.add_argument("--max-takeaways", type=int, default=6)
    args = parser.parse_args()
    print(
        summarize_transcript(
            args.transcript_path,
            args.summary_path,
            prompt_path=args.prompt_path,
            max_takeaways=args.max_takeaways,
            model=args.summary_model,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
