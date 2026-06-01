from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from waterfall_agent_pipelines.adapters import InMemorySourceAdapter
from waterfall_agent_pipelines.models import SourceRecord
from waterfall_agent_pipelines.orchestrator import WaterfallOrchestrator
from waterfall_agent_pipelines.pipeline import PipelineConfig, SourceConfig


class WaterfallOrchestratorTests(unittest.TestCase):
    def test_prioritized_fresh_source_wins_conflict(self) -> None:
        crm = InMemorySourceAdapter(
            {
                "lead_1": [
                    SourceRecord(
                        source="crm",
                        entity_id="lead_1",
                        fields={"email": "old@example.com"},
                        confidence=0.82,
                        observed_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
                    )
                ]
            }
        )
        enrichment = InMemorySourceAdapter(
            {
                "lead_1": [
                    SourceRecord(
                        source="enrichment",
                        entity_id="lead_1",
                        fields={"email": "current@example.com"},
                        confidence=0.96,
                        observed_at=datetime(2026, 5, 25, tzinfo=timezone.utc),
                    )
                ]
            }
        )

        orchestrator = WaterfallOrchestrator(
            PipelineConfig(
                sources=[
                    SourceConfig("enrichment", enrichment, priority=0),
                    SourceConfig("crm", crm, priority=1),
                ],
                required_fields={"email"},
            )
        )

        brief = orchestrator.build_brief("lead_1")

        self.assertTrue(brief.is_actionable)
        self.assertEqual("current@example.com", brief.resolved["email"].value)
        self.assertEqual("email", brief.conflicts[0].field)

    def test_string_resolution_preserves_source_casing(self) -> None:
        adapter = InMemorySourceAdapter(
            {
                "acct_1": [
                    SourceRecord(
                        source="warehouse",
                        entity_id="acct_1",
                        fields={"company_name": "Northstar Analytics Inc."},
                        confidence=0.95,
                    ),
                    SourceRecord(
                        source="crm",
                        entity_id="acct_1",
                        fields={"company_name": "northstar analytics inc."},
                        confidence=0.81,
                    ),
                ]
            }
        )
        orchestrator = WaterfallOrchestrator(
            PipelineConfig(sources=[SourceConfig("warehouse", adapter, priority=0)])
        )

        brief = orchestrator.build_brief("acct_1")

        self.assertEqual("Northstar Analytics Inc.", brief.resolved["company_name"].value)

    def test_missing_required_field_blocks_actionability(self) -> None:
        adapter = InMemorySourceAdapter(
            {
                "acct_1": [
                    SourceRecord(
                        source="crm",
                        entity_id="acct_1",
                        fields={"company_name": "Acme"},
                    )
                ]
            }
        )
        orchestrator = WaterfallOrchestrator(
            PipelineConfig(
                sources=[SourceConfig("crm", adapter, priority=0)],
                required_fields={"company_name", "billing_status"},
            )
        )

        brief = orchestrator.build_brief("acct_1")

        self.assertFalse(brief.is_actionable)
        self.assertEqual("missing_required_field", brief.quality_findings[0].code)


if __name__ == "__main__":
    unittest.main()
