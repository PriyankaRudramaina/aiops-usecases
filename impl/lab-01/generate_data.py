"""Synthetic telemetry generator — writes the RCA *fingerprint* into Application Insights.

The fingerprint (healthy -> faulty p95 ms): payments-sql-db 53->1500, payment-service 394->1782,
checkout-api 483->1858 (~19% errors), inventory-service flat 79->81 (0% errors).

Two paths:
  * aggregate(window)      — sample ~3000 traces locally, return per-node p50/p95/errRate (--dry-run).
  * emit_to_azure(conn..)  — emit a backdated HEALTHY window then a FAULTY window via the Azure Monitor
                             OpenTelemetry exporter (one TracerProvider per service, leaf-only CLIENT
                             dependency spans), then write the deploy marker to .deploys.json.

CLI:
  python generate_data.py --fault bad_deploy --dry-run
  python generate_data.py --fault bad_deploy --fast-forward
  python generate_data.py --fault slow_dependency --slow-target inventory-sql-db --fast-forward
"""
from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import topology

_HERE = Path(__file__).resolve().parent
DEPLOYS_FILE = _HERE / ".deploys.json"

# ~3000 traces for the dry-run aggregate; fewer per window when emitting for real (fast ingestion).
DRYRUN_TRACES = 3000
EMIT_TRACES_PER_WINDOW = 600

# Backdated window bounds in "minutes ago" (start, end) — chosen so the agent's faulty window
# (last 10 min) and baseline window (22..12 min ago) each cleanly contain one of these.
WINDOWS = {"healthy": (21, 13), "faulty": (9, 2)}

_Z95 = 1.6448536269514722  # standard-normal 95th percentile

# --- Healthy baseline per node: (p50_ms, p95_ms, err_rate) ---
HEALTHY = {
    "frontend-web":     (240, 520, 0.0),
    "checkout-api":     (210, 483, 0.0),
    "payment-service":  (165, 394, 0.0),
    "inventory-service":(38,  79,  0.0),
    "payments-sql-db":  (24,  53,  0.0),
    "inventory-sql-db": (20,  45,  0.0),
    "payment-gateway":  (110, 250, 0.0),
}

# --- Faulty values assigned by ROLE on the affected path (so moving the fault still reads true) ---
FAULTY_DEP    = (1150, 1500, 0.0)   # the slow dependency (the smoking gun)
FAULTY_OWNER  = (1400, 1782, 0.0)   # the service that owns the slow dependency
FAULTY_ENTRY  = (1450, 1858, 0.20)  # checkout-api — the symptom everyone sees (errors here)
FAULTY_FRONT  = (1500, 1905, 0.0)   # frontend-web — rises in turn at the top


def _owner_of(target: str) -> str:
    """The service that directly calls `target` (its owner)."""
    for caller, callee, _t in topology.EDGES:
        if callee == target and topology.NODES.get(caller) == "service":
            return caller
    raise KeyError(f"no owning service for dependency '{target}'")


def build_scenario(fault: str, slow_target: str = "payments-sql-db") -> dict:
    """Return {'healthy': {...}, 'faulty': {...}} where each maps node -> (p50, p95, err, kind)."""
    if fault not in ("healthy", "slow_dependency", "bad_deploy"):
        raise ValueError(f"unknown fault '{fault}'")
    if slow_target not in topology.DEPENDENCY_TARGETS:
        raise ValueError(f"slow_target must be one of {topology.DEPENDENCY_TARGETS}")

    def with_kind(profile: dict) -> dict:
        return {n: (p50, p95, err, topology.NODES[n]) for n, (p50, p95, err) in profile.items()}

    healthy = with_kind(HEALTHY)

    if fault == "healthy":
        return {"healthy": healthy, "faulty": with_kind(HEALTHY)}

    # Degraded faulty window: start from healthy + ~2ms jitter on everything, then bump the path.
    faulty = {n: (p50 + 2, p95 + 2, err) for n, (p50, p95, err) in HEALTHY.items()}
    owner = _owner_of(slow_target)
    faulty[slow_target] = FAULTY_DEP
    faulty[owner] = FAULTY_OWNER
    faulty["checkout-api"] = FAULTY_ENTRY
    faulty["frontend-web"] = FAULTY_FRONT
    return {"healthy": healthy, "faulty": with_kind(faulty)}


# --------------------------------------------------------------------------- sampling / aggregate

def _sample(p50: float, p95: float, n: int, rng: random.Random) -> list[float]:
    """Draw n latencies from a log-normal fit to (p50, p95)."""
    mu = math.log(p50)
    sigma = max(1e-6, (math.log(p95) - math.log(p50)) / _Z95)
    return [math.exp(mu + sigma * rng.gauss(0.0, 1.0)) for _ in range(n)]


def _percentile(values: list[float], q: float) -> float:
    s = sorted(values)
    if not s:
        return 0.0
    k = (len(s) - 1) * q / 100.0
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return s[int(k)]
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def aggregate(window: dict, n: int = DRYRUN_TRACES, seed: int = 7) -> dict:
    """Sample the window and return {node: {p50, p95, errRate, cnt, kind}} — no Azure."""
    rng = random.Random(seed)
    out: dict[str, dict] = {}
    for node, (p50, p95, err, kind) in window.items():
        lat = _sample(p50, p95, n, rng)
        fails = sum(1 for _ in range(n) if rng.random() < err)
        out[node] = {
            "p50": round(_percentile(lat, 50), 1),
            "p95": round(_percentile(lat, 95), 1),
            "errRate": round(fails / n, 3),
            "cnt": n,
            "kind": kind,
        }
    return out


def print_dry_run(fault: str, slow_target: str, seed: int) -> None:
    scen = build_scenario(fault, slow_target)
    print(f"\n=== DRY RUN -- fault={fault}, slow_target={slow_target} ===")
    for label in ("healthy", "faulty"):
        agg = aggregate(scen[label], seed=seed)
        print(f"\n[{label} window]")
        print(f"  {'node':<18} {'kind':<8} {'p50':>7} {'p95':>7} {'err%':>6}")
        for node in HEALTHY:  # stable order
            r = agg[node]
            print(f"  {node:<18} {r['kind']:<8} {r['p50']:>7} {r['p95']:>7} {r['errRate']*100:>5.1f}")
    print()


# --------------------------------------------------------------------------- emit to Azure

def _write_deploy_marker(boundary_epoch: float, slow_target: str) -> None:
    """Stamp the deploy marker (the prime suspect) into the side store at the window boundary."""
    owner = _owner_of(slow_target)
    marker = {
        "service": owner,
        "version": "v2.4.1",
        "changeRef": "PR-3471 optimize payment lookup",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(boundary_epoch)),
    }
    DEPLOYS_FILE.write_text(json.dumps([marker], indent=2), encoding="utf-8")
    print(f"deploy marker -> {DEPLOYS_FILE.name}: {marker['service']} {marker['version']}")


def emit_to_azure(
    connection_string: str,
    fault: str,
    slow_target: str = "payments-sql-db",
    n_per_window: int = EMIT_TRACES_PER_WINDOW,
    seed: int = 7,
) -> None:
    """Emit backdated HEALTHY then FAULTY windows as nested OTel spans to Application Insights."""
    from opentelemetry import trace as ot_trace
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.trace import SpanKind, Status, StatusCode
    from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter

    rng = random.Random(seed)
    scen = build_scenario(fault, slow_target)

    # One TracerProvider per service so cloud_RoleName is correct.
    providers: dict[str, TracerProvider] = {}
    tracers = {}
    for svc in topology.SERVICES:
        provider = TracerProvider(resource=Resource.create({"service.name": svc}))
        # Pass tracer_provider so the exporter reads THIS provider's resource (correct cloud_RoleName)
        # instead of falling back to the unset global ProxyTracerProvider (which has no .resource).
        exporter = AzureMonitorTraceExporter(
            connection_string=connection_string, tracer_provider=provider
        )
        provider.add_span_processor(
            BatchSpanProcessor(
                exporter,
                max_queue_size=32768,
                max_export_batch_size=512,
                schedule_delay_millis=500,
            )
        )
        providers[svc] = provider
        tracers[svc] = provider.get_tracer("generate_data")

    MS = 1_000_000  # ns per ms
    US = 1_000      # ns per us
    now_ns = time.time_ns()

    def lat_ns(node: str, window: dict) -> int:
        p50, p95, _err, _kind = window[node]
        return int(_sample(p50, p95, 1, rng)[0] * MS)

    total = 0
    for label, (start_min, end_min) in WINDOWS.items():
        window = scen[label]
        win_start_ns = now_ns - start_min * 60 * MS * 1000  # minutes -> ns
        win_end_ns = now_ns - end_min * 60 * MS * 1000
        step = max(1, (win_end_ns - win_start_ns) // max(1, n_per_window))

        for i in range(n_per_window):
            t0 = win_start_ns + i * step
            fail = label == "faulty" and rng.random() < window["checkout-api"][2]

            # frontend-web SERVER (root)
            fe = tracers["frontend-web"].start_span(
                "GET /checkout", kind=SpanKind.SERVER, start_time=t0
            )
            fe_ctx = ot_trace.set_span_in_context(fe)

            # checkout-api SERVER
            co_start = t0 + 1 * US
            co = tracers["checkout-api"].start_span(
                "POST /api/checkout", kind=SpanKind.SERVER, start_time=co_start, context=fe_ctx
            )
            co_ctx = ot_trace.set_span_in_context(co)
            if fail:
                co.set_attribute("http.response.status_code", 500)
                co.set_status(Status(StatusCode.ERROR, "checkout timed out"))
                co.record_exception(
                    TimeoutError("timed out after 1500ms"),
                    attributes={
                        "exception.type": "System.TimeoutException",
                        "exception.message": "The operation timed out after 1500ms",
                    },
                )
            else:
                co.set_attribute("http.response.status_code", 200)

            # payment-service SERVER
            pay_start = co_start + 1 * US
            pay = tracers["payment-service"].start_span(
                "POST /pay", kind=SpanKind.SERVER, start_time=pay_start, context=co_ctx
            )
            pay_ctx = ot_trace.set_span_in_context(pay)
            # leaf CLIENT dependency: payments-sql-db (SQL)
            sql = tracers["payment-service"].start_span(
                "SELECT payments", kind=SpanKind.CLIENT, start_time=pay_start + 1 * US, context=pay_ctx
            )
            sql.set_attribute("db.system", "mssql")
            sql.set_attribute("db.name", "payments-sql-db")
            sql.set_attribute("db.statement", "SELECT * FROM payments WHERE id=@id")
            sql.end(end_time=pay_start + 1 * US + lat_ns("payments-sql-db", window))
            # leaf CLIENT dependency: payment-gateway (HTTP)
            gw = tracers["payment-service"].start_span(
                "POST payment-gateway", kind=SpanKind.CLIENT, start_time=pay_start + 1 * US, context=pay_ctx
            )
            gw.set_attribute("http.request.method", "POST")
            gw.set_attribute("peer.service", "payment-gateway")
            gw.end(end_time=pay_start + 1 * US + lat_ns("payment-gateway", window))
            pay.end(end_time=pay_start + lat_ns("payment-service", window))

            # inventory-service SERVER
            inv_start = co_start + 2 * US
            inv = tracers["inventory-service"].start_span(
                "GET /inventory", kind=SpanKind.SERVER, start_time=inv_start, context=co_ctx
            )
            inv_ctx = ot_trace.set_span_in_context(inv)
            # leaf CLIENT dependency: inventory-sql-db (SQL)
            isql = tracers["inventory-service"].start_span(
                "SELECT inventory", kind=SpanKind.CLIENT, start_time=inv_start + 1 * US, context=inv_ctx
            )
            isql.set_attribute("db.system", "mssql")
            isql.set_attribute("db.name", "inventory-sql-db")
            isql.set_attribute("db.statement", "SELECT * FROM inventory WHERE sku=@sku")
            isql.end(end_time=inv_start + 1 * US + lat_ns("inventory-sql-db", window))
            inv.end(end_time=inv_start + lat_ns("inventory-service", window))

            # close request spans (inner first)
            co.end(end_time=co_start + lat_ns("checkout-api", window))
            fe.end(end_time=t0 + lat_ns("frontend-web", window))

            total += 1
            if total % 150 == 0:
                for prov in providers.values():
                    prov.force_flush()

        print(f"[{label}] emitted {n_per_window} traces "
              f"({start_min}..{end_min} min ago)")

    # deploy marker at the faulty-window boundary
    if fault == "bad_deploy":
        boundary_epoch = (now_ns - WINDOWS["faulty"][0] * 60 * MS * 1000) / 1e9
        _write_deploy_marker(boundary_epoch, slow_target)
    else:
        # clear any stale marker so the scenario stays clean
        if DEPLOYS_FILE.exists():
            DEPLOYS_FILE.write_text("[]", encoding="utf-8")

    print("flushing exporters...")
    for prov in providers.values():
        prov.force_flush()
        prov.shutdown()
    print(f"done -- {total} traces. Allow 1-3 min for App Insights ingestion before querying.")


# --------------------------------------------------------------------------- CLI

def main() -> None:
    ap = argparse.ArgumentParser(description="Synthetic RCA telemetry generator")
    ap.add_argument("--fault", choices=["bad_deploy", "slow_dependency", "healthy"], default="bad_deploy")
    ap.add_argument("--slow-target", choices=["payments-sql-db", "inventory-sql-db"], default="payments-sql-db")
    ap.add_argument("--minutes", type=int, default=10, help="window length cap (max 10)")
    ap.add_argument("--fast-forward", action="store_true", help="emit backdated windows immediately")
    ap.add_argument("--dry-run", action="store_true", help="aggregate locally, print numbers, no Azure")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    if args.minutes > 10:
        print("--minutes capped at 10")
        args.minutes = 10

    if args.dry_run:
        print_dry_run(args.fault, args.slow_target, args.seed)
        return

    import config

    conn = config.appinsights_connection_string()
    emit_to_azure(conn, args.fault, args.slow_target, seed=args.seed)


if __name__ == "__main__":
    main()
