"""Lab 3, Step 5: log every tool call to evidence/tool_calls.jsonl.

One JSON object per line: timestamp, tool name, arguments, a short summary of
the result and the duration in milliseconds. Also records which question the
call belonged to, so you can show entries for all six questions.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_FILE = Path(__file__).resolve().parent / "evidence" / "tool_calls.jsonl"


def summarise(text, limit=140):
    """One short line: collapse whitespace and truncate."""
    flat = " ".join(str(text).split())
    return flat if len(flat) <= limit else flat[: limit - 3] + "..."


def log_tool_call(tool, arguments, result_text, duration_ms,
                  question_id=None, is_error=False, path=None):
    target = Path(path or LOG_FILE)
    target.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question_id": question_id,
        "tool": tool,
        "arguments": arguments,
        "result_summary": summarise(result_text),
        "is_error": is_error,
        "duration_ms": duration_ms,
    }
    with open(target, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry