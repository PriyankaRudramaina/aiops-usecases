# Prompt 02 — generate_data.py

**Goal:** a synthetic telemetry generator that produces a realistic **alert storm** — one root fault
echoing into hundreds of correlated alerts across the checkout path — plus an optional **second,
independent** fault so you can later prove the agents produce *two* incidents, not one. An offline
`--dry-run` lets you verify the numbers before spending anything.

**Before you run this:** `config.py`, `topology.py`, `.env`.

---

### Paste into GitHub Copilot Chat

```
Create generate_data.py — one flat, readable file that emits synthetic App Insights telemetry for an
e-commerce checkout platform, producing a multi-service ALERT STORM from a single root fault. Use
topology.SERVICES / DEPENDENCY_TARGETS.

Scenario via --fault:
- "error_storm": payments-sql-db (a leaf SQL dependency of payment-service) starts timing out at 20:12.
  The failure CASCADES UP the path: payment-service requests time out (System.TimeoutException), then
  checkout-api returns 5xx, then frontend-web returns 5xx. Over ~90 seconds this emits HUNDREDS of
  correlated failure signals (failed requests + exceptions) across payments-sql-db -> payment-service ->
  checkout-api -> frontend-web. inventory-service / inventory-sql-db stay healthy (the control path).
  Target a realistic raw count (e.g. ~350-400 failures) so the storm is convincing.
- --second-fault inventory : ALSO inject an INDEPENDENT storm on the inventory path (inventory-sql-db
  -> inventory-service -> checkout-api) starting a few seconds apart, so the data contains TWO distinct
  incidents (used later to prove correlation, not blind merging).

Each failure carries a 'problem' signature: the exception type (e.g. System.TimeoutException,
Sql.Timeout) or the HTTP resultCode (500/503), plus the service (cloud_RoleName) and operation name,
so downstream correlation can group by (service, problem).

Two paths:
1. aggregate(window) — sample the storm and return {total_alerts, per_service:{service:count},
   per_problem:{problem:count}}. Used by --dry-run (no Azure).
2. emit_to_azure(connection_string, ...) — emit the backdated storm using the Azure Monitor
   OpenTelemetry exporter. CRITICAL details (same hygiene as lab-01/02):
   - One opentelemetry TracerProvider PER service with Resource service.name=<service>, so
     cloud_RoleName is correct. Pass tracer_provider=<that provider> to AzureMonitorTraceExporter.
   - BatchSpanProcessor(max_queue_size=32768, max_export_batch_size=512, schedule_delay_millis=500) and
     force_flush periodically (every ~150 traces) so a dense burst doesn't drop spans.
   - Failed requests set ERROR status + http.response.status_code (500/503) and record_exception with
     attributes {"exception.type": <problem>, "exception.message": ...}. Leaf SQL/gateway CLIENT
     dependency spans carry the originating timeout.
   - Backdate the whole storm to end ~2 min ago; --fast-forward compresses it into one burst.

CLI: --fault {error_storm}, --second-fault {inventory}, --minutes (cap at 15), --fast-forward,
--dry-run, --seed. Read the connection string from config.appinsights_connection_string().
```

---

### Quick check
`python generate_data.py --fault error_storm --dry-run` prints `total_alerts ≈ 380` spread across
payment-service / checkout-api / frontend-web (+ payments-sql-db), inventory ~0. Add `--second-fault
inventory` and you'll see inventory counts appear too. Then for real:
`python generate_data.py --fault error_storm --fast-forward` (wait ~1-2 min for ingestion).

➡️ Next: **`03_sample_signals.md`**.
