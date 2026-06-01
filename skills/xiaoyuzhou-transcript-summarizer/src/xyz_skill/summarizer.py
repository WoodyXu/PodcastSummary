import re
from pathlib import Path


def summarize_transcript(
    transcript_path: Path,
    summary_path: Path,
    *,
    prompt_path: Path,
    max_takeaways: int = 6,
    model: str = "agent",
) -> Path:
    transcript = transcript_path.read_text(encoding="utf-8")
    prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""
    if model == "agent":
        content = _agent_summary_request(prompt, transcript_path)
    else:
        content = _heuristic_summary(transcript, max_takeaways=max_takeaways)
    summary_path.write_text(content, encoding="utf-8")
    return summary_path


def _agent_summary_request(prompt: str, transcript_path: Path) -> str:
    return (
        "# 播客要点总结\n\n"
        "请当前 agent 读取完整文字稿并按下方 Prompt 生成最终总结。\n\n"
        f"完整文字稿：`{transcript_path}`\n\n"
        "## Prompt\n\n"
        f"{prompt.strip()}\n"
    )


def _heuristic_summary(transcript: str, *, max_takeaways: int) -> str:
    cleaned = re.sub(r"^#.*$", "", transcript, flags=re.MULTILINE)
    sentences = [item.strip() for item in re.split(r"[。！？\n]+", cleaned) if len(item.strip()) >= 18]
    selected: list[str] = []
    seen: set[str] = set()
    for sentence in sentences:
        key = sentence[:24]
        if key in seen:
            continue
        seen.add(key)
        selected.append(sentence)
        if len(selected) >= max_takeaways:
            break
    if not selected:
        selected = ["文字稿内容较短，未能抽取出足够明确的要点。"]
    lines = ["# 播客要点总结", ""]
    for index, sentence in enumerate(selected[:max_takeaways], start=1):
        title = sentence[:24].rstrip("，,；;：:")
        lines.extend([f"## {index}. {title}", "", f"{sentence}。", ""])
    return "\n".join(lines).strip() + "\n"
