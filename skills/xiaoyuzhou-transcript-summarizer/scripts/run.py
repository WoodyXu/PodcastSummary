import argparse
from pathlib import Path

from _bootstrap import add_src_to_path

SKILL_DIR = add_src_to_path()

from xyz_skill.errors import SkillError
from xyz_skill.pipeline import load_config, run_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Transcribe and summarize a Xiaoyuzhou episode.")
    parser.add_argument("url")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--chunk-minutes", type=int, default=30)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--transcriber", default="faster-whisper", choices=["faster-whisper", "openai-whisper", "custom-command"])
    parser.add_argument("--summary-model", default="agent", choices=["heuristic", "agent"])
    parser.add_argument("--config", type=Path)
    parser.add_argument("--keep-temp", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = load_config(args.config)
        result = run_pipeline(
            args.url,
            skill_dir=SKILL_DIR,
            output_dir=Path(args.output_dir),
            chunk_minutes=args.chunk_minutes,
            workers=args.workers,
            transcriber=args.transcriber,
            summary_model=args.summary_model,
            config=config,
        )
    except SkillError as exc:
        print(str(exc))
        return 1
    print(f"任务目录：{result.task_dir}")
    print(f"完整文字稿：{result.full_transcript_path}")
    if result.summary_path:
        print(f"总结文件：{result.summary_path}")
        print(result.summary_path.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
