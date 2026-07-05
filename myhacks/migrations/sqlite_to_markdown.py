from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from myhacks.core.records import TABLES, connect, upsert, write_manifest


def migrate_sqlite_to_markdown(source: Path, target: Path) -> dict[str, Any]:
    """Migrate a legacy SQLite runtime file into Markdown record files."""
    if not source.exists():
        raise FileNotFoundError(source)
    store = connect(target)
    migrated: dict[str, int] = {}
    with sqlite3.connect(source) as db:
        db.row_factory = sqlite3.Row
        available_tables = {
            row["name"]
            for row in db.execute(
                "select name from sqlite_master where type = 'table' and name not like 'sqlite_%'"
            ).fetchall()
        }
        for table in TABLES:
            if table not in available_tables:
                migrated[table] = 0
                continue
            rows = db.execute(f'select * from "{table}"').fetchall()
            for index, row in enumerate(rows, start=1):
                data = _normalize_row(dict(row))
                item_id = str(data.get("id") or f"{table}_{index}")
                data["id"] = item_id
                upsert(store, table, item_id, data)
            migrated[table] = len(rows)
    manifest = write_manifest(store)
    return {"source": str(source), "target": str(target), "migrated": migrated, "total": manifest["total"]}


def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for key, value in row.items():
        if isinstance(value, str):
            normalized[key] = _parse_json_if_possible(value)
        else:
            normalized[key] = value
    return normalized


def _parse_json_if_possible(value: str) -> Any:
    stripped = value.strip()
    if not stripped:
        return value
    if stripped[0] not in "[{":
        return value
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        return value
