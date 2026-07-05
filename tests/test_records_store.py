from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from typer.testing import CliRunner

from myhacks.cli import app
from myhacks.core.records import connect, get, upsert, validate_records, write_manifest
from myhacks.migrations.sqlite_to_markdown import migrate_sqlite_to_markdown


def test_records_validate_manifest_and_atomic_write(tmp_path: Path) -> None:
    conn = connect(tmp_path / "records")

    upsert(conn, "tasks", "task_demo", {"id": "task_demo", "title": "Demo task", "created_at": "2026-01-01"})

    assert get(conn, "tasks", "task_demo")["title"] == "Demo task"  # type: ignore[index]
    assert validate_records(conn).ok

    manifest = write_manifest(conn)

    assert manifest["total"] == 1
    assert (tmp_path / "records" / "MANIFEST.md").exists()
    assert json.loads((tmp_path / "records" / "index.json").read_text(encoding="utf-8"))["total"] == 1
    assert not list((tmp_path / "records").glob("*.tmp"))


def test_records_validate_reports_broken_markdown(tmp_path: Path) -> None:
    conn = connect(tmp_path / "records")
    broken = tmp_path / "records" / "tasks" / "task_broken.md"
    broken.write_text("---\nid: wrong\ntype: logs\n---\n\n# Broken\n", encoding="utf-8")

    result = validate_records(conn)

    assert not result.ok
    assert len(result.issues) == 3


def test_records_cli_validate_manifest_and_doctor(tmp_path: Path) -> None:
    runner = CliRunner()
    env = {
        "MYHACKS_ROOT": str(tmp_path),
        "MYHACKS_RECORDS_DIR": str(tmp_path / "records"),
        "MYHACKS_IGNORE_CONSTITUTION": "true",
    }

    assert runner.invoke(app, ["init"], env=env).exit_code == 0
    assert runner.invoke(app, ["records", "validate"], env=env).exit_code == 0
    manifest = runner.invoke(app, ["records", "manifest"], env=env)
    doctor = runner.invoke(app, ["doctor"], env=env)

    assert manifest.exit_code == 0
    assert "MANIFEST.md" in manifest.output
    assert doctor.exit_code == 0
    assert "validation ok: True" in doctor.output


def test_legacy_sqlite_migration_writes_markdown_records(tmp_path: Path) -> None:
    source = tmp_path / "legacy.sqlite"
    with sqlite3.connect(source) as db:
        db.execute("create table tasks (id text primary key, title text, area text, goal text, created_at text)")
        db.execute(
            "insert into tasks values (?, ?, ?, ?, ?)",
            ("task_legacy", "Legacy task", "home", "Move old runtime", "2026-01-01"),
        )

    result = migrate_sqlite_to_markdown(source, tmp_path / "records")

    assert result["total"] == 1
    assert (tmp_path / "records" / "tasks" / "task_legacy.md").exists()
    assert (tmp_path / "records" / "MANIFEST.md").exists()
