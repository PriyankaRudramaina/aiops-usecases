"""topology-mcp — read-only wrapper over topology.py (the service graph + walks)."""
from __future__ import annotations

from fastmcp import FastMCP

import topology

mcp = FastMCP("topology")


@mcp.tool()
def get_topology() -> dict:
    """The full service graph: nodes, edges, and the service list."""
    return topology.get_topology()


@mcp.tool()
def walk_downstream(service: str) -> dict:
    """Everything `service` depends on (directly or transitively), nearest hop first."""
    return {"service": service, "downstream": topology.walk_downstream(service)}


@mcp.tool()
def walk_upstream(service: str) -> dict:
    """Everything that depends on `service` (directly or transitively), nearest hop first."""
    return {"service": service, "upstream": topology.walk_upstream(service)}


if __name__ == "__main__":
    import mcp_runtime

    mcp_runtime.run_quiet(mcp, "topology")
