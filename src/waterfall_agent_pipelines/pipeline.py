from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from .models import SourceRecord


class SourceAdapter(Protocol):
    def fetch(self, entity_id: str) -> list[SourceRecord]:
        ...


@dataclass(frozen=True)
class SourceConfig:
    name: str
    adapter: SourceAdapter
    priority: int
    enabled: bool = True


@dataclass(frozen=True)
class PipelineConfig:
    sources: list[SourceConfig]
    required_fields: set[str] = field(default_factory=set)
    minimum_confidence: float = 0.72
