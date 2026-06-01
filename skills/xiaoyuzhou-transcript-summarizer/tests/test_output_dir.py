from pathlib import Path

from xyz_skill.pipeline import infer_project_root, resolve_output_dir


def test_relative_output_dir_resolves_under_project_root(tmp_path):
    project_root = tmp_path / "project"
    skill_dir = project_root / ".codex" / "skills" / "xiaoyuzhou-transcript-summarizer"

    resolved = resolve_output_dir(Path("output"), infer_project_root(skill_dir))

    assert resolved == project_root.resolve() / "output"


def test_absolute_output_dir_is_preserved():
    output_dir = Path("/tmp/custom-output")

    assert resolve_output_dir(output_dir, Path("/tmp/project")) == output_dir
