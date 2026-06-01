from __future__ import annotations

from datetime import datetime, timezone

from .adapters import InMemorySourceAdapter
from .models import SourceRecord
from .orchestrator import WaterfallOrchestrator
from .pipeline import PipelineConfig, SourceConfig

try:
    from fastapi import FastAPI, HTTPException
except ImportError:  # pragma: no cover
    FastAPI = None
    HTTPException = Exception


def create_demo_orchestrator() -> WaterfallOrchestrator:
    crm = InMemorySourceAdapter(
        {
            "acct_123": [
                SourceRecord(
                    source="crm",
                    entity_id="acct_123",
                    record_id="sf_001",
                    confidence=0.86,
                    observed_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
                    fields={
                        "company_name": "Northstar Analytics",
                        "employee_count": 240,
                        "billing_status": "active",
                    },
                )
            ]
        }
    )
    warehouse = InMemorySourceAdapter(
        {
            "acct_123": [
                SourceRecord(
                    source="warehouse",
                    entity_id="acct_123",
                    record_id="dw_889",
                    confidence=0.93,
                    observed_at=datetime(2026, 5, 24, tzinfo=timezone.utc),
                    fields={
                        "company_name": "Northstar Analytics Inc.",
                        "employee_count": 260,
                        "billing_status": "active",
                        "last_invoice_total": 12800.50,
                    },
                )
            ]
        }
    )
    return WaterfallOrchestrator(
        PipelineConfig(
            sources=[
                SourceConfig(name="warehouse", adapter=warehouse, priority=0),
                SourceConfig(name="crm", adapter=crm, priority=1),
            ],
            required_fields={"company_name", "billing_status"},
        )
    )


if FastAPI is not None:
    app = FastAPI(title="Waterfall Agent Data Pipelines")
    orchestrator = create_demo_orchestrator()

    @app.get("/brief/{entity_id}")
    def get_brief(entity_id: str) -> dict:
        brief = orchestrator.build_brief(entity_id)
        if not brief.resolved:
            raise HTTPException(status_code=404, detail="No records found for entity.")
        return brief.to_agent_json()
else:  # pragma: no cover
    app = None
