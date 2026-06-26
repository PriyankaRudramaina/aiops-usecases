"""deployments-mcp — read-only access to the deploy side store (.deploys.json).

The deploy marker is written by generate_data.py at the faulty-window boundary (NOT customEvents),
so the Validator can correlate the change that landed just before onset.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from fastmcp import FastMCP

mcp = FastMCP("deployments")

_DEPLOYS_FILE = Path(__file__).resolve().parent / ".deploys.json"


def _parse_epoch(ts: str) -> float:
    """Parse an ISO-8601 'Z' timestamp to epoch seconds."""
    try:
        return time.mktime(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
    except Exception:
        return 0.0


@mcp.tool()
def recent_deployments(within_minutes: int = 1440, service: str | None = None) -> dict:
    """Deployments within the last `within_minutes`, optionally filtered by service, newest first."""
    if not _DEPLOYS_FILE.exists():
        return {"deployments": []}
    try:
        records = json.loads(_DEPLOYS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"deployments": []}

    now = time.time()
    cutoff = now - within_minutes * 60
    out = []
    for d in records:
        age_ok = _parse_epoch(d.get("timestamp", "")) >= cutoff
        svc_ok = service is None or d.get("service") == service
        if age_ok and svc_ok:
            out.append(d)
    out.sort(key=lambda d: d.get("timestamp", ""), reverse=True)
    return {"deployments": out}


if __name__ == "__main__":
    import mcp_runtime

    mcp_runtime.run_quiet(mcp, "deployments")
