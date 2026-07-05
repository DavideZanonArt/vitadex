from __future__ import annotations

from pathlib import Path

import pytest

from myhacks.core.records import MarkdownRecordStore, connect, init_records
from myhacks.services.memory_service import MemoryService
from myhacks.services.task_service import TaskService


@pytest.fixture()
def conn(tmp_path: Path) -> MarkdownRecordStore:
    connection = connect(tmp_path / "records")
    init_records(connection)
    return connection


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture()
def memory(conn: MarkdownRecordStore, root: Path) -> MemoryService:
    return MemoryService(conn, root)


@pytest.fixture()
def tasks(conn: MarkdownRecordStore) -> TaskService:
    return TaskService(conn)
