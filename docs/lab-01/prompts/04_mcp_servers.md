# Prompt 04 — the three MCP servers

**Goal:** the read-only tools the agents act through — telemetry, topology, deployments — each a
small **FastMCP** server (the standalone `fastmcp` library) over **Streamable HTTP**, with clean
demo logs via a shared launcher.

**Before you run this:** `config.py`, `topology.py`, `generate_data.py` (for the deploy side store),
and the `fastmcp` library installed (`uv add fastmcp`).

---

### Paste into GitHub Copilot Chat

```
Create three flat FastMCP servers using the standalone fastmcp library (from fastmcp import FastMCP
— NOT mcp.server.fastmcp), each runnable standalone and serving over Streamable HTTP. Each:
mcp = FastMCP(<name>); tools are decorated @mcp.tool() and return plain dicts (type any optional arg
as `str | None = None` so schema generation is happy); end with
if __name__=="__main__": import mcp_runtime; mcp_runtime.run_quiet(mcp, "<key>").

Also create mcp_runtime.py — one shared launcher run_quiet(mcp, name) so all three log cleanly:
- serve Streamable HTTP at /mcp:
  mcp.run(transport="http", host=config.MCP_HOST, port=config.MCP_PORTS[name], path="/mcp",
          stateless_http=True, show_banner=False, log_level="warning",
          uvicorn_config={"access_log": False})
- before running, quiet the noise: set the "asyncio" logger to CRITICAL (mutes the benign Windows
  ProactorEventLoop ConnectionResetError logged every time a stateless client drops its socket) and
  set the "mcp", "uvicorn", "uvicorn.access", "uvicorn.error", "sse_starlette" loggers to WARNING
  (drops the per-request "Processing request of type ..." / "Terminating session: ..." / access lines).
- print one startup line: f"{name}-mcp -> {config.mcp_url(name)}" with flush=True.
(In fastmcp 3.x host/port/stateless_http move from the constructor to run(); transport "http" IS
Streamable HTTP and its default path is already /mcp, matching config.mcp_url.)

telemetry_server.py  (port key "telemetry") — queries Application Insights. Build a LogsQueryClient
with config.get_credential() and query the RESOURCE scope:
client.query_resource(config.appinsights_resource_id(), kql, timespan=timedelta(minutes=...)) so the
classic table names (requests/dependencies/exceptions) resolve. IMPORTANT: scope every query to the
known topology — filter requests/exceptions with `where cloud_RoleName in (<topology.SERVICES>)` and
dependencies with `where target in (<topology.DEPENDENCY_TARGETS>)` — so the agents never see the
framework's own self-observability spans. Time windows are "minutes ago" bounds
(where timestamp between (ago({since}m)..ago({until}m))). Tools:
- query_kql(kql, timespan_minutes=60)
- get_service_health(since_minutes=10, until_minutes=0): per cloud_RoleName p50/p95/errRate/cnt.
- get_dependency_latency(since_minutes=10, until_minutes=0): per target,type p95/cnt, slowest first.
- get_exceptions(since_minutes=10, until_minutes=0): per cloud_RoleName,type cnt.
- compare_windows(faulty_since=10, faulty_until=0, base_since=22, base_until=12): join service +
  dependency health between the two windows -> {services:[{name,healthy_p95,faulty_p95,faulty_errRate}],
  dependencies:[{name,type,healthy_p95,faulty_p95}]} (the before/after view).

topology_server.py  (port key "topology") — wraps topology.py: get_topology(), walk_downstream(service),
walk_upstream(service).

deployments_server.py  (port key "deployments") — recent_deployments(within_minutes=1440, service=None):
read .deploys.json (next to this file), filter by age + optional service, newest first.
```

---

### Quick check
`python topology_server.py` prints one clean line — `topology-mcp -> http://127.0.0.1:8102/mcp` —
and serves there (Ctrl+C to stop); no banner and no per-request spam. You'll start all three
together with the next prompt.

➡️ Next: **`05_serve_mcp.md`**.
