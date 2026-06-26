"""telemetry-mcp — read-only KQL tools over Application Insights.

Every query is scoped to the known topology (cloud_RoleName in SERVICES, target in
DEPENDENCY_TARGETS) so the agents never see the framework's own self-observability spans.
Queries use the App Insights RESOURCE scope so the classic table names (requests / dependencies /
exceptions) resolve.
"""
from __future__ import annotations

from datetime import timedelta

from fastmcp import FastMCP

import config
import topology

mcp = FastMCP("telemetry")

_SERVICES = ", ".join(f"'{s}'" for s in topology.SERVICES)
_TARGETS = ", ".join(f"'{t}'" for t in topology.DEPENDENCY_TARGETS)

_client = None


def _logs_client():
    global _client
    if _client is None:
        from azure.monitor.query import LogsQueryClient

        _client = LogsQueryClient(config.get_credential())
    return _client


def _window(since_minutes: int, until_minutes: int) -> str:
    return f"| where timestamp between (ago({since_minutes}m)..ago({until_minutes}m))"


def _query(kql: str, timespan_minutes: int) -> list[dict]:
    """Run KQL at the App Insights resource scope, return rows as a list of dicts."""
    from azure.monitor.query import LogsQueryStatus

    resp = _logs_client().query_resource(
        config.appinsights_resource_id(),
        kql,
        timespan=timedelta(minutes=timespan_minutes),
    )
    tables = resp.tables if resp.status == LogsQueryStatus.SUCCESS else (resp.partial_data or [])
    rows: list[dict] = []
    for t in tables:
        cols = list(t.columns)
        for r in t.rows:
            rows.append(dict(zip(cols, r)))
    return rows


@mcp.tool()
def query_kql(kql: str, timespan_minutes: int = 60) -> dict:
    """Run an arbitrary read-only KQL query at the App Insights resource scope."""
    return {"rows": _query(kql, timespan_minutes)}


@mcp.tool()
def get_service_health(since_minutes: int = 10, until_minutes: int = 0) -> dict:
    """Per-service request health (p50/p95/errRate/cnt) for the window, slowest first."""
    kql = f"""requests
{_window(since_minutes, until_minutes)}
| where cloud_RoleName in ({_SERVICES})
| summarize p50=percentile(duration,50), p95=percentile(duration,95),
            cnt=count(), errs=countif(success == false) by cloud_RoleName
| extend errRate = round(todouble(errs) / cnt, 3)
| project name=cloud_RoleName, p50=round(p50,1), p95=round(p95,1), errRate, cnt
| order by p95 desc"""
    return {"services": _query(kql, since_minutes + 2)}


@mcp.tool()
def get_dependency_latency(since_minutes: int = 10, until_minutes: int = 0) -> dict:
    """Per-dependency latency (p95/cnt) for the window, slowest first."""
    kql = f"""dependencies
{_window(since_minutes, until_minutes)}
| where target in ({_TARGETS})
| summarize p95=percentile(duration,95), cnt=count() by target, type
| project name=target, type, p95=round(p95,1), cnt
| order by p95 desc"""
    return {"dependencies": _query(kql, since_minutes + 2)}


@mcp.tool()
def get_exceptions(since_minutes: int = 10, until_minutes: int = 0) -> dict:
    """Exception counts per service and type for the window."""
    kql = f"""exceptions
{_window(since_minutes, until_minutes)}
| where cloud_RoleName in ({_SERVICES})
| summarize cnt=count() by cloud_RoleName, type
| project name=cloud_RoleName, type, cnt
| order by cnt desc"""
    return {"exceptions": _query(kql, since_minutes + 2)}


@mcp.tool()
def compare_windows(
    faulty_since: int = 10,
    faulty_until: int = 0,
    base_since: int = 22,
    base_until: int = 12,
) -> dict:
    """Before/after view: join service + dependency health between a faulty and a baseline window."""
    faulty_svc = {r["name"]: r for r in get_service_health(faulty_since, faulty_until)["services"]}
    base_svc = {r["name"]: r for r in get_service_health(base_since, base_until)["services"]}
    faulty_dep = {r["name"]: r for r in get_dependency_latency(faulty_since, faulty_until)["dependencies"]}
    base_dep = {r["name"]: r for r in get_dependency_latency(base_since, base_until)["dependencies"]}

    services = []
    for name in topology.SERVICES:
        f = faulty_svc.get(name, {})
        b = base_svc.get(name, {})
        services.append({
            "name": name,
            "healthy_p95": b.get("p95"),
            "faulty_p95": f.get("p95"),
            "faulty_errRate": f.get("errRate"),
        })

    dependencies = []
    for name in topology.DEPENDENCY_TARGETS:
        f = faulty_dep.get(name, {})
        b = base_dep.get(name, {})
        dependencies.append({
            "name": name,
            "type": f.get("type") or b.get("type"),
            "healthy_p95": b.get("p95"),
            "faulty_p95": f.get("p95"),
        })

    return {"services": services, "dependencies": dependencies}


if __name__ == "__main__":
    import mcp_runtime

    mcp_runtime.run_quiet(mcp, "telemetry")
