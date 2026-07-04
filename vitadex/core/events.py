from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def append_event(events_dir: Path, event: dict[str, Any]) -> Path:
    """Append one redacted event to the monthly JSONL journal."""
    timestamp = str(event.get("timestamp") or event.get("created_at") or "")
    month = timestamp[:7] if len(timestamp) >= 7 else "undated"
    events_dir.mkdir(parents=True, exist_ok=True)
    path = events_dir / f"{month}.jsonl"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True, default=str))
        handle.write("\n")
    return path
