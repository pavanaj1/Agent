from __future__ import annotations

from dataclasses import dataclass

from .models import SourceRecord


@dataclass(frozen=True)
class InMemorySourceAdapter:
    records: dict[str, list[SourceRecord]]

    def fetch(self, entity_id: str) -> list[SourceRecord]:
        return self.records.get(entity_id, [])
