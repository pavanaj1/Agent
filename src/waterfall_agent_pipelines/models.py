from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class SourceRecord:
    source: str
    entity_id: str
    fields: dict[str, Any]
    confidence: float = 1.0
    observed_at: datetime = field(default_factory=utc_now)
    record_id: str | None = None


@dataclass(frozen=True)
class FieldEvidence:
    source: str
    field: str
    value: Any
    confidence: float
    observed_at: datetime
    source_priority: int
    record_id: str | None = None

    @property
    def score(self) -> float:
        freshness_bonus = min(max(self.observed_at.timestamp(), 0) / 4_102_444_800, 1) * 0.05
        priority_penalty = self.source_priority * 0.03
        return max(min(self.confidence + freshness_bonus - priority_penalty, 1), 0)


@dataclass(frozen=True)
class ResolvedField:
    value: Any
    confidence: float
    source: str
    evidence: list[FieldEvidence]


@dataclass(frozen=True)
class Conflict:
    field: str
    selected_value: Any
    rejected_values: list[Any]
    evidence: list[FieldEvidence]


@dataclass(frozen=True)
class QualityFinding:
    code: str
    message: str
    severity: str
    field: str | None = None


@dataclass(frozen=True)
class AgentBrief:
    entity_id: str
    resolved: dict[str, ResolvedField]
    conflicts: list[Conflict]
    quality_findings: list[QualityFinding]
    generated_at: datetime = field(default_factory=utc_now)

    @property
    def is_actionable(self) -> bool:
        return not any(f.severity == "error" for f in self.quality_findings)

    def to_agent_json(self) -> dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "generated_at": self.generated_at.isoformat(),
            "is_actionable": self.is_actionable,
            "resolved": {
                field: {
                    "value": resolved.value,
                    "confidence": round(resolved.confidence, 4),
                    "source": resolved.source,
                    "evidence_count": len(resolved.evidence),
                }
                for field, resolved in self.resolved.items()
            },
            "conflicts": [
                {
                    "field": conflict.field,
                    "selected_value": conflict.selected_value,
                    "rejected_values": conflict.rejected_values,
                    "sources": sorted({item.source for item in conflict.evidence}),
                }
                for conflict in self.conflicts
            ],
            "quality_findings": [
                {
                    "code": finding.code,
                    "message": finding.message,
                    "severity": finding.severity,
                    "field": finding.field,
                }
                for finding in self.quality_findings
            ],
        }
