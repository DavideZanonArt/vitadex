from __future__ import annotations

from typing import Any

from myhacks.core.logging import audit
from myhacks.core.records import MarkdownRecordStore, get, list_rows


class AuditService:
    def __init__(self, conn: MarkdownRecordStore):
        self.conn = conn

    def record(self, event_type: str, summary: str, **kwargs: Any) -> dict[str, Any]:
        return audit(self.conn, event_type, summary, **kwargs)

    def list(self) -> list[dict[str, Any]]:
        return list_rows(self.conn, "logs")

    def show(self, log_id: str) -> dict[str, Any] | None:
        return get(self.conn, "logs", log_id)
