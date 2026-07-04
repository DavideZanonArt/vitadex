from __future__ import annotations

from vitadex.core.records import clear
from vitadex.models.memory import MemoryRecord


def test_memory_add_search_deactivate(memory):
    record = memory.add(
        MemoryRecord(
            text="I prefer temporary rentals in Munich with Wi-Fi.",
            type="preference",
            area="home",
            tags=["munich"],
        )
    )
    assert memory.search("Munich")[0].id == record.id
    memory.deactivate(record.id)
    assert memory.search("Munich") == []
    assert memory.list(active_only=False)[0].active is False


def test_memory_records_can_be_rebuilt_from_markdown(memory):
    record = memory.add(
        MemoryRecord(
            text="Store durable context in local Markdown.",
            type="decision",
            area="decisions",
            tags=["storage"],
        )
    )

    clear(memory.conn, "memory")

    rebuilt = memory.rebuild_records_from_markdown()

    assert [item.id for item in rebuilt] == [record.id]
    assert memory.search("Markdown")[0].id == record.id
