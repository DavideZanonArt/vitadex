from __future__ import annotations

import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

TABLES = ["memory", "tasks", "plans", "approvals", "followups", "logs", "usage_logs", "panels"]
MANIFEST_NAME = "MANIFEST.md"
INDEX_NAME = "index.json"


@dataclass(frozen=True)
class RecordValidationIssue:
    path: str
    message: str


@dataclass(frozen=True)
class RecordValidationResult:
    ok: bool
    records: int
    issues: list[RecordValidationIssue]

    def model_dump(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "records": self.records,
            "issues": [issue.__dict__ for issue in self.issues],
        }


class MarkdownRecordStore:
    def __init__(self, records_dir: Path, *, events_dir: Path | None = None):
        self.records_dir = records_dir
        self.events_dir = events_dir or (records_dir.parent / "events")

    def init(self) -> None:
        self.records_dir.mkdir(parents=True, exist_ok=True)
        for table in TABLES:
            (self.records_dir / table).mkdir(parents=True, exist_ok=True)

    def close(self) -> None:
        return None


def connect(records_dir: Path, *, events_dir: Path | None = None) -> MarkdownRecordStore:
    store = MarkdownRecordStore(_normalize_records_dir(records_dir), events_dir=events_dir)
    store.init()
    return store


def init_records(conn: MarkdownRecordStore) -> None:
    conn.init()


def upsert(conn: MarkdownRecordStore, table: str, item_id: str, data: dict[str, Any]) -> None:
    with _record_lock(conn):
        _table_dir(conn, table).mkdir(parents=True, exist_ok=True)
        path = _record_path(conn, table, item_id)
        _atomic_write(path, _render_record(table, item_id, data))


def get(conn: MarkdownRecordStore, table: str, item_id: str) -> dict[str, Any] | None:
    path = _record_path(conn, table, item_id)
    if not path.exists():
        return None
    return _parse_record(path)


def list_rows(conn: MarkdownRecordStore, table: str) -> list[dict[str, Any]]:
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


def delete(conn: MarkdownRecordStore, table: str, item_id: str) -> None:
    with _record_lock(conn):
        path = _record_path(conn, table, item_id)
        if path.exists():
            path.unlink()


def clear(conn: MarkdownRecordStore, table: str) -> None:
    with _record_lock(conn):
        for path in _table_dir(conn, table).glob("*.md"):
            path.unlink()


def validate_records(conn: MarkdownRecordStore) -> RecordValidationResult:
    issues: list[RecordValidationIssue] = []
    count = 0
    if not conn.records_dir.exists():
        return RecordValidationResult(
            ok=False,
            records=0,
            issues=[RecordValidationIssue(str(conn.records_dir), "records directory does not exist")],
        )
    for table in TABLES:
        table_dir = conn.records_dir / table
        if not table_dir.exists():
            issues.append(RecordValidationIssue(str(table_dir), "missing record type directory"))
            continue
        for path in sorted(table_dir.glob("*.md")):
            count += 1
            _validate_record_file(path, table, issues)
    return RecordValidationResult(ok=not issues, records=count, issues=issues)


def write_manifest(conn: MarkdownRecordStore) -> dict[str, Any]:
    manifest = _build_manifest(conn)
    _atomic_write(conn.records_dir / INDEX_NAME, json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    _atomic_write(conn.records_dir / MANIFEST_NAME, _render_manifest(manifest))
    return manifest


def _normalize_records_dir(path: Path) -> Path:
    return path.expanduser()


def _table_dir(conn: MarkdownRecordStore, table: str) -> Path:
    if table not in TABLES:
        raise ValueError(f"Unknown record type: {table}")
    return conn.records_dir / table


def _record_path(conn: MarkdownRecordStore, table: str, item_id: str) -> Path:
    if "/" in item_id or "\\" in item_id or item_id in {"", ".", ".."}:
        raise ValueError(f"Unsafe record id: {item_id}")
    return _table_dir(conn, table) / f"{item_id}.md"


def _render_record(table: str, item_id: str, data: dict[str, Any]) -> str:
    title = data.get("title") or data.get("summary") or data.get("text") or item_id
    created_at = data.get("created_at") or data.get("timestamp") or ""
    updated_at = data.get("updated_at") or created_at
    payload = dict(data)
    payload.setdefault("id", item_id)
    payload = _json_safe(payload)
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
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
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


def _parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    try:
        frontmatter = text.split("---", 2)[1]
    except IndexError:
        return {}
    data: dict[str, str] = {}
    for line in frontmatter.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip()
    return data


def _validate_record_file(path: Path, table: str, issues: list[RecordValidationIssue]) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        issues.append(RecordValidationIssue(str(path), "file is not valid UTF-8"))
        return
    frontmatter = _parse_frontmatter(text)
    if not frontmatter:
        issues.append(RecordValidationIssue(str(path), "missing YAML frontmatter"))
    elif frontmatter.get("id") != path.stem:
        issues.append(RecordValidationIssue(str(path), "frontmatter id must match filename"))
    if frontmatter and frontmatter.get("type") != table:
        issues.append(RecordValidationIssue(str(path), "frontmatter type must match directory"))
    marker = "```json"
    if marker not in text:
        issues.append(RecordValidationIssue(str(path), "missing JSON payload block"))
        return
    try:
        payload = json.loads(text.split(marker, 1)[1].split("```", 1)[0].strip())
    except (json.JSONDecodeError, IndexError):
        issues.append(RecordValidationIssue(str(path), "JSON payload block is invalid"))
        return
    if not isinstance(payload, dict):
        issues.append(RecordValidationIssue(str(path), "JSON payload must be an object"))
        return
    if str(payload.get("id") or path.stem) != path.stem:
        issues.append(RecordValidationIssue(str(path), "payload id must match filename"))


def _build_manifest(conn: MarkdownRecordStore) -> dict[str, Any]:
    tables: dict[str, Any] = {}
    total = 0
    for table in TABLES:
        rows: list[dict[str, Any]] = []
        table_dir = conn.records_dir / table
        for path in sorted(table_dir.glob("*.md")) if table_dir.exists() else []:
            record = _parse_record(path)
            rows.append(
                {
                    "id": record.get("id") or path.stem,
                    "title": record.get("title") or record.get("summary") or record.get("text") or path.stem,
                    "created_at": record.get("created_at") or record.get("timestamp") or "",
                    "updated_at": record.get("updated_at") or record.get("created_at") or record.get("timestamp") or "",
                    "path": str(path.relative_to(conn.records_dir)),
                }
            )
        total += len(rows)
        tables[table] = {"count": len(rows), "records": rows}
    return {"format": "vitadex-records-v1", "records_dir": str(conn.records_dir), "total": total, "tables": tables}


def _render_manifest(manifest: dict[str, Any]) -> str:
    lines = ["# VitaDex Records Manifest", "", "Generated from Markdown record files. Do not edit by hand.", ""]
    lines.append(f"- Format: `{manifest['format']}`")
    lines.append(f"- Total records: {manifest['total']}")
    lines.append("")
    for table in TABLES:
        info = manifest["tables"][table]
        lines.append(f"## {table}")
        lines.append("")
        lines.append(f"Count: {info['count']}")
        lines.append("")
        for record in info["records"]:
            title = str(record["title"]).replace("\n", " ").strip()
            lines.append(f"- `{record['id']}` - {title} ({record['path']})")
        if not info["records"]:
            lines.append("- none")
        lines.append("")
    return "\n".join(lines)


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


@contextmanager
def _record_lock(conn: MarkdownRecordStore, *, timeout_seconds: float = 5.0) -> Iterator[None]:
    conn.records_dir.mkdir(parents=True, exist_ok=True)
    lock_path = conn.records_dir / ".records.lock"
    deadline = time.monotonic() + timeout_seconds
    fd: int | None = None
    while fd is None:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for records lock: {lock_path}") from exc
            time.sleep(0.05)
    try:
        os.write(fd, str(os.getpid()).encode("utf-8"))
        yield
    finally:
        os.close(fd)
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


def _json_safe(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))
