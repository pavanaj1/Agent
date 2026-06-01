from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from waterfall_agent_pipelines.api import create_demo_orchestrator


if __name__ == "__main__":
    brief = create_demo_orchestrator().build_brief("acct_123")
    print(json.dumps(brief.to_agent_json(), indent=2, default=str))
