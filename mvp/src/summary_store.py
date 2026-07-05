from pathlib import Path

SUMMARY_DIR = Path(__file__).resolve().parent.parent / "data" / "summaries"


def _path(session_id: str) -> Path:
    return SUMMARY_DIR / f"{session_id}.md"


def load_summary(session_id: str) -> str:
    p = _path(session_id)
    return p.read_text(encoding="utf-8") if p.exists() else ""


def append_summary(session_id: str, text: str):
    if not text or not text.strip():
        return
    SUMMARY_DIR.mkdir(parents=True, exist_ok=True)
    existing = load_summary(session_id)
    next_seq = existing.count("## ") + 1
    with _path(session_id).open("a", encoding="utf-8") as f:
        f.write(f"## {next_seq}화\n{text.strip()}\n\n")


def reset_summary(session_id: str):
    p = _path(session_id)
    if p.exists():
        p.unlink()
