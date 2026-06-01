# Waterfall Agent Data Pipelines

Waterfall is a middleware enrichment layer for autonomous agents. It sits between messy operational systems and agent runtimes, resolves conflicting records, and returns a compact, provenance-backed brief that an agent can trust.

The core idea: agents should not spend context window or tool calls deciding whether Salesforce, HubSpot, Stripe, or a warehouse row is correct. Waterfall performs deterministic stitching first, then hands the agent clean fields, confidence scores, conflict notes, and source lineage.

## What This MVP Contains

- A dependency-light Python core for enrichment pipelines.
- Source adapters that return normalized records.
- Field-level resolution using source priority, confidence, and freshness.
- Conflict tracking with provenance.
- Quality gates for required fields and confidence thresholds.
- Agent-ready JSON briefs.
- A FastAPI-compatible API shell.
- Example data and tests.

## Core Flow

```text
agent request
  -> Waterfall pipeline
  -> source adapters
  -> normalize records
  -> resolve field evidence
  -> apply quality gates
  -> return clean brief with provenance
```

## Quick Start

Run the tests:

```powershell
python -m unittest discover tests
```

Run the example:

```powershell
python examples/run_pipeline.py
```

The API shell lives in `src/waterfall_agent_pipelines/api.py`. Install FastAPI and Uvicorn to serve it:

```powershell
pip install fastapi uvicorn
uvicorn waterfall_agent_pipelines.api:app --reload
```

## Design Principle

The output is intentionally boring and precise. Every resolved value includes confidence and evidence, so an autonomous agent can act from a compact brief instead of improvising over messy rows.
