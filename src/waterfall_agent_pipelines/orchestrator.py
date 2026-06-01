from __future__ import annotations

from collections import defaultdict
from typing import Any

from .models import (
    AgentBrief,
    Conflict,
    FieldEvidence,
    QualityFinding,
    ResolvedField,
    SourceRecord,
)
from .pipeline import PipelineConfig


class WaterfallOrchestrator:
    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def build_brief(self, entity_id: str) -> AgentBrief:
        records = self._fetch_records(entity_id)
        evidence_by_field = self._collect_evidence(records)
        resolved, conflicts = self._resolve_fields(evidence_by_field)
        findings = self._quality_findings(resolved)
        return AgentBrief(
            entity_id=entity_id,
            resolved=resolved,
            conflicts=conflicts,
            quality_findings=findings,
        )

    def _fetch_records(self, entity_id: str) -> list[SourceRecord]:
        records: list[SourceRecord] = []
        for source in sorted(self.config.sources, key=lambda item: item.priority):
            if not source.enabled:
                continue
            for record in source.adapter.fetch(entity_id):
                records.append(record)
        return records

    def _collect_evidence(self, records: list[SourceRecord]) -> dict[str, list[FieldEvidence]]:
        source_priorities = {source.name: source.priority for source in self.config.sources}
        evidence_by_field: dict[str, list[FieldEvidence]] = defaultdict(list)

        for record in records:
            priority = source_priorities.get(record.source, 100)
            for field, value in record.fields.items():
                if value is None or value == "":
                    continue
                evidence_by_field[field].append(
                    FieldEvidence(
                        source=record.source,
                        field=field,
                        value=value,
                        confidence=record.confidence,
                        observed_at=record.observed_at,
                        source_priority=priority,
                        record_id=record.record_id,
                    )
                )
        return dict(evidence_by_field)

    def _resolve_fields(
        self,
        evidence_by_field: dict[str, list[FieldEvidence]],
    ) -> tuple[dict[str, ResolvedField], list[Conflict]]:
        resolved: dict[str, ResolvedField] = {}
        conflicts: list[Conflict] = []

        for field, evidence in evidence_by_field.items():
            grouped = self._group_equivalent_values(evidence)
            ranked = sorted(
                grouped.items(),
                key=lambda item: self._group_score(item[1]),
                reverse=True,
            )
            _, selected_evidence = ranked[0]
            selected_value = self._representative_value(selected_evidence)
            confidence = self._group_score(selected_evidence)
            resolved[field] = ResolvedField(
                value=selected_value,
                confidence=confidence,
                source=sorted(selected_evidence, key=lambda item: item.score, reverse=True)[0].source,
                evidence=selected_evidence,
            )

            rejected = [
                self._representative_value(group)
                for _, group in ranked[1:]
                if self._is_material_conflict(selected_evidence, group)
            ]
            if rejected:
                conflicts.append(
                    Conflict(
                        field=field,
                        selected_value=selected_value,
                        rejected_values=rejected,
                        evidence=evidence,
                    )
                )

        return resolved, conflicts

    def _quality_findings(self, resolved: dict[str, ResolvedField]) -> list[QualityFinding]:
        findings: list[QualityFinding] = []
        for field in sorted(self.config.required_fields):
            if field not in resolved:
                findings.append(
                    QualityFinding(
                        code="missing_required_field",
                        message=f"Required field '{field}' was not resolved.",
                        severity="error",
                        field=field,
                    )
                )

        for field, value in sorted(resolved.items()):
            if value.confidence < self.config.minimum_confidence:
                findings.append(
                    QualityFinding(
                        code="low_confidence_field",
                        message=f"Resolved field '{field}' is below the confidence threshold.",
                        severity="warning",
                        field=field,
                    )
                )
        return findings

    def _group_equivalent_values(self, evidence: list[FieldEvidence]) -> dict[Any, list[FieldEvidence]]:
        grouped: dict[Any, list[FieldEvidence]] = defaultdict(list)
        for item in evidence:
            grouped[self._canonical_value(item.value)].append(item)
        return dict(grouped)

    def _canonical_value(self, value: Any) -> Any:
        if isinstance(value, str):
            return " ".join(value.casefold().strip().split())
        return value

    def _group_score(self, evidence: list[FieldEvidence]) -> float:
        if not evidence:
            return 0
        best = max(item.score for item in evidence)
        corroboration_bonus = min((len({item.source for item in evidence}) - 1) * 0.04, 0.12)
        return round(min(best + corroboration_bonus, 1), 4)

    def _representative_value(self, evidence: list[FieldEvidence]) -> Any:
        return sorted(evidence, key=lambda item: item.score, reverse=True)[0].value

    def _is_material_conflict(self, selected: list[FieldEvidence], rejected: list[FieldEvidence]) -> bool:
        if not rejected:
            return False
        return self._group_score(rejected) >= max(self.config.minimum_confidence - 0.1, 0.55)
