from __future__ import annotations

import json
from pathlib import Path
from typing import Any

TABLES = ["memory", "tasks", "plans", "approvals", "followups", "logs", "usage_logs", "panels"]


class MarkdownDB:
    def __init__(self, records_dir: Path):
        self.records_dir = records_dir

    def init(self) -> None:
        self.records_dir.mkdir(parents=True, exist_ok=True)
        for table in TABLES:
            (self.records_dir / table).mkdir(parents=True, exist_ok=True)

    def close(self) -> None:
        return None


def connect(records_dir: Path) -> MarkdownDB:
    store = MarkdownDB(_normalize_records_dir(records_dir))
    store.init()
    return store


def init_db(conn: MarkdownDB) -> None:
    conn.init()


def upsert(conn: MarkdownDB, table: str, item_id: str, data: dict[str, Any]) -> None:
    _table_dir(conn, table).mkdir(parents=True, exist_ok=True)
    path = _record_path(conn, table, item_id)
    path.write_text(_render_record(table, item_id, data), encoding="utf-8")


def get(conn: MarkdownDB, table: str, item_id: str) -> dict[str, Any] | None:
    path = _record_path(conn, table, item_id)
    if not path.exists():
        return None
    return _parse_record(path)


def list_rows(conn: MarkdownDB, table: str) -> list[dict[str, Any]]:
    rows = [(_parse_record(path), path.stat().st_mtime_ns) for path in sorted(_table_dir(conn, table).glob("*.md"))]
    ordered = sorted(
        rows,
        key=lambda item: (
            str(item[0].get("updated_at") or ""),
            str(item[0].get("created_at") or ""),
            item[1],
            str(item[0].get("id") or ""),
        ),
        reverse=True,
    )
    return [row for row, _ in ordered]


def delete(conn: MarkdownDB, table: str, item_id: str) -> None:
    path = _record_path(conn, table, item_id)
    if path.exists():
        path.unlink()


def clear(conn: MarkdownDB, table: str) -> None:
    for path in _table_dir(conn, table).glob("*.md"):
        path.unlink()


def _normalize_records_dir(path: Path) -> Path:
    return path.expanduser()


def _table_dir(conn: MarkdownDB, table: str) -> Path:
    if table not in TABLES:
        raise ValueError(f"Unknown table: {table}")
    return conn.records_dir / table


def _record_path(conn: MarkdownDB, table: str, item_id: str) -> Path:
    return _table_dir(conn, table) / f"{item_id}.md"


def _render_record(table: str, item_id: str, data: dict[str, Any]) -> str:
    title = data.get("title") or data.get("summary") or data.get("text") or item_id
    created_at = data.get("created_at") or data.get("timestamp") or ""
    updated_at = data.get("updated_at") or created_at
    payload = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
    return "\n".join(
        [
            "---",
            f"id: {item_id}",
            f"type: {table}",
            f"created_at: {created_at}",
            f"updated_at: {updated_at}",
            "---",
            "",
            f"# {title}",
            "",
            "```json",
            payload,
            "```",
            "",
        ]
    )


def _parse_record(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    marker = "```json"
    if marker not in text:
        return _parse_frontmatter_only(path, text)
    payload = text.split(marker, 1)[1].split("```", 1)[0].strip()
    return json.loads(payload)


def _parse_frontmatter_only(path: Path, text: str) -> dict[str, Any]:
    data: dict[str, Any] = {"id": path.stem}
    if text.startswith("---"):
        frontmatter = text.split("---", 2)[1]
        for line in frontmatter.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return data
