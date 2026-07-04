from __future__ import annotations

from pathlib import Path

import pytest

from vitadex.core.db import MarkdownDB, connect, init_db
from vitadex.services.memory_service import MemoryService
from vitadex.services.task_service import TaskService


@pytest.fixture()
def conn(tmp_path: Path) -> MarkdownDB:
    connection = connect(tmp_path / "records")
    init_db(connection)
    return connection


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture()
def memory(conn: MarkdownDB, root: Path) -> MemoryService:
    return MemoryService(conn, root)


@pytest.fixture()
def tasks(conn: MarkdownDB) -> TaskService:
    return TaskService(conn)
