# Prompt 02 — generate_data.py

**Goal:** a synthetic telemetry generator that writes the RCA fingerprint into Application Insights,
with an offline `--dry-run` so you can verify the numbers before spending anything.

**Before you run this:** `config.py`, `topology.py`, `.env`.

---

### Paste into GitHub Copilot Chat

```
Create generate_data.py — one flat, readable file that emits synthetic App Insights telemetry for
an e-commerce checkout platform, reproducing this fingerprint in the FAULTY window (healthy ->
faulty p95 ms): payments-sql-db 53->1500, payment-service 394->1782, checkout-api 483->1858 with
~19% errors, inventory-service flat 79->81 (0% errors). Use topology.SERVICES.

Scenarios via build_scenario(fault, slow_target="payments-sql-db"):
- "healthy": both windows baseline.
- "slow_dependency": the chosen SQL target degrades to ~1500ms p95; its owning service, then
  checkout-api, then frontend-web rise in turn; everything else gets ~2ms jitter.
- "bad_deploy": slow_dependency PLUS a deploy marker (payment-service v2.4.1, "PR-3471 optimize
  payment lookup") and a System.TimeoutException on checkout-api. (owner of payments-sql-db is
  payment-service, of inventory-sql-db is inventory-service.)

Sampling: draw each latency from a log-normal fit to (p50, p95); services fail at their error_rate.

Two paths:
1. aggregate(window) — sample ~3000 traces and return per-node p50/p95/errRate. Used by --dry-run
   (no Azure).
2. emit_to_azure(connection_string, ...) — emit a backdated HEALTHY window then a FAULTY window
   ending ~2 min ago, using the Azure Monitor OpenTelemetry exporter. CRITICAL details:
   - One opentelemetry TracerProvider PER service with Resource service.name=<service>, so
     cloud_RoleName is correct. Pass tracer_provider=<that provider> to AzureMonitorTraceExporter.
   - Use BatchSpanProcessor(max_queue_size=32768, max_export_batch_size=512, schedule_delay_millis=500)
     and force_flush periodically (every ~150 traces) so a dense burst doesn't drop spans.
   - Each trace nests SERVER request spans (frontend->checkout->{payment, inventory}) using explicit
     start_time/end_time (backdated, nanoseconds) and parent context. ONLY leaf resources emit CLIENT
     dependency spans: payment-service->payments-sql-db (SQL: db.system=sql, db.name=target,
     server.address=target), payment-service->payment-gateway (HTTP), inventory-service->inventory-sql-db
     (SQL). Do NOT emit inter-service HTTP dependency spans (keeps payments-sql-db the slowest dependency).
   - Failed checkout requests set ERROR status + http.response.status_code=500 and record_exception
     with attributes {"exception.type":"System.TimeoutException","exception.message":...}.
   - Write the deploy marker to a side store .deploys.json (NOT customEvents), stamped at the window boundary.

CLI: --fault {bad_deploy,slow_dependency,healthy}, --slow-target {payments-sql-db,inventory-sql-db},
--minutes (cap windows at 10), --fast-forward, --dry-run, --seed. Read the connection string from
config.appinsights_connection_string().
```

---

### Quick check
`python generate_data.py --fault bad_deploy --dry-run` prints faulty payments-sql-db p95 ≈ 1490 and
checkout-api ≈ 1858 / 19%. Then for real: `python generate_data.py --fault bad_deploy --fast-forward`.

➡️ Next: **`03_sample_signals.md`**.
