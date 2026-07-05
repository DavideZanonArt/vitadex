from __future__ import annotations

import re
from pathlib import Path

from myhacks.models.memory import MemoryRecord

STORED_RECORD_RE = re.compile(
    r"^-\s+`(?P<id>mem_[a-f0-9]+)`\s+\[(?P<review>[^\]]+)\]\s+"
    r"\((?P<confidence>[^,\)]+),\s*(?P<sensitivity>[^\)]+)\)\s+(?P<text>.+)$"
)


def import_markdown_file(path: Path, *, area: str = "main") -> list[MemoryRecord]:
    if not path.exists():
        return []
    records: list[MemoryRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#") or raw in {"---", "..."}:
            continue
        match = STORED_RECORD_RE.match(raw)
        if match:
            records.append(
                MemoryRecord(
                    id=match.group("id"),
                    text=match.group("text").strip(),
                    canonical_text=match.group("text").strip(),
                    type="imported_note",
                    area=area,  # type: ignore[arg-type]
                    source="imported",
                    confidence=match.group("confidence").strip(),  # type: ignore[arg-type]
                    sensitivity=match.group("sensitivity").strip(),  # type: ignore[arg-type]
                    review_status=match.group("review").strip(),  # type: ignore[arg-type]
                )
            )
            continue
        text = raw.removeprefix("-").strip()
        if text and not text.startswith("```"):
            records.append(
                MemoryRecord(
                    text=text,
                    canonical_text=text,
                    type="imported_note",
                    area=area,  # type: ignore[arg-type]
                    source="imported",
                    review_status="needs_review",
                )
            )
    return records
