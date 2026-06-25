# Prompt 02 — generate_data.py

**Goal:** a synthetic telemetry generator that writes the **anomaly-detection scenarios** into
Application Insights — a long **healthy window with seasonality** (to train the model on "normal for
this hour"), plus the three live cases the demo needs: a **spike**, a **gradual leak**, and a
**high-but-expected seasonal burst**. An offline `--dry-run` lets you verify the numbers before
spending anything.

**Before you run this:** `config.py`, `topology.py`, `.env`.

---

### Paste into GitHub Copilot Chat

```
Create generate_data.py — one flat, readable file that emits synthetic App Insights telemetry for an
e-commerce checkout platform, designed for anomaly detection (the model learns a SEASONAL multivariate
baseline, then we score live windows against it). Use topology.SERVICES / DEPENDENCY_TARGETS.

Seasonality model: each service has a baseline p95 that varies by hour-of-day. payment-service has a
nightly BATCH WINDOW (hours 1..3) where p95 is legitimately ~2x its midday baseline (e.g. midday ~310
ms, batch ~600 ms) — this is NORMAL, just time-dependent. Other services are roughly flat across hours.
errRate ~0 in all healthy hours.

Scenarios via --fault:
- "healthy": emit MANY backdated 1-minute buckets spread across a full simulated 24h (param --hours,
  default 24, sampled so every hour is represented), applying the seasonal profile. This is the
  TRAINING data — the model must see the batch bump as normal-for-that-hour.
- "slow_dependency": a faulty live window where the chosen SQL target (--slow-target, default
  payments-sql-db) degrades to ~1400 ms p95; its owning service then checkout-api rise in turn; errors
  appear on checkout-api. THE SPIKE — a clear, sudden multivariate anomaly.
- "gradual_leak": a faulty live window where one service (--leak-target, default payment-service)
  p95 CREEPS upward across the window (e.g. 320 -> 540 ms) with no single breach point. THE TREND —
  what a static threshold misses until it's too late.
- "seasonal_normal": a live window where payment-service p95 is high (~600 ms) BUT stamped at a batch
  hour (--at-hour, default 2). THE TRAP — high but expected; the model + baseline agent must NOT flag it.

Time-of-day: --at-hour sets the hourofday stamped on a live window's traces (default = a midday hour
12 for the fault scenarios, 2 for seasonal_normal) so scoring sees the right seasonal context. Stamp
every request span with custom dimensions: sample.hourofday (the intended hour), sample.dayofweek (a
CONSTANT, so day-of-week never becomes a spurious anomaly driver), and sample.kind — "healthy" for the
healthy scenario, "live" for the fault scenarios. The "kind" tag is what lets training + the seasonal
profile use HEALTHY data only, so a live spike can never pollute the baseline it's scored against.

Sampling: draw each latency from a log-normal fit to (p50, p95) for the active hour; services fail at
their error_rate.

Two paths:
1. aggregate(window) — sample ~3000 traces and return per-node p50/p95/errRate/reqRate. Used by
   --dry-run (no Azure).
2. emit_to_azure(connection_string, ...) — emit the backdated traces using the Azure Monitor
   OpenTelemetry exporter. CRITICAL details (same hygiene as lab-01):
   - One opentelemetry TracerProvider PER service with Resource service.name=<service>, so
     cloud_RoleName is correct. Pass tracer_provider=<that provider> to AzureMonitorTraceExporter.
   - Use BatchSpanProcessor(max_queue_size=32768, max_export_batch_size=512, schedule_delay_millis=500)
     and force_flush periodically (every ~150 traces) so a dense burst doesn't drop spans.
   - Each trace nests SERVER request spans (frontend->checkout->{payment, inventory}) using explicit
     backdated start_time/end_time (nanoseconds) and parent context. ONLY leaf resources emit CLIENT
     dependency spans: payment-service->payments-sql-db (SQL: db.system=sql, db.name=target,
     server.address=target), payment-service->payment-gateway (HTTP), inventory-service->inventory-sql-db
     (SQL). Do NOT emit inter-service HTTP dependency spans.
   - Failed checkout requests set ERROR status + http.response.status_code=500.

CLI: --fault {healthy,slow_dependency,gradual_leak,seasonal_normal}, --slow-target, --leak-target,
--at-hour, --hours (healthy span), --minutes (cap live windows at 10), --fast-forward, --dry-run, --seed.
Read the connection string from config.appinsights_connection_string().
```

---

### Quick check
`python generate_data.py --fault slow_dependency --dry-run` prints payments-sql-db faulty p95 ≈ 1400
and checkout-api errors > 0; `python generate_data.py --fault seasonal_normal --dry-run` prints
payment-service p95 ≈ 600 at hour 2. Then for real, in order:

```powershell
python generate_data.py --fault healthy --hours 24 --fast-forward   # training data (once)
python generate_data.py --fault slow_dependency --fast-forward       # the live spike to score later
```

➡️ Next: **`03_sample_signals.md`**.
