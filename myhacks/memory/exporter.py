from __future__ import annotations

from pathlib import Path

from myhacks.memory.markdown_store import MarkdownMemoryStore
from myhacks.models.memory import MemoryRecord


def export_markdown(memory_dir: Path, records: list[MemoryRecord]) -> Path:
    return MarkdownMemoryStore(memory_dir).export_records(records)
