from pathlib import Path
import sys


def add_src_to_path() -> Path:
    skill_dir = Path(__file__).resolve().parents[1]
    src_dir = skill_dir / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    return skill_dir
