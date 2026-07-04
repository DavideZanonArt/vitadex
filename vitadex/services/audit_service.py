from __future__ import annotations

from typing import Any

from vitadex.core.db import MarkdownDB, get, list_rows
from vitadex.core.logging import audit


class AuditService:
    def __init__(self, conn: MarkdownDB):
        self.conn = conn

    def record(self, event_type: str, summary: str, **kwargs: Any) -> dict[str, Any]:
        return audit(self.conn, event_type, summary, **kwargs)

    def list(self) -> list[dict[str, Any]]:
        return list_rows(self.conn, "logs")

    def show(self, log_id: str) -> dict[str, Any] | None:
        return get(self.conn, "logs", log_id)
