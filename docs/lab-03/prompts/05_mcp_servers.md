# Prompt 05 — the two MCP servers (telemetry + azureml)

**Goal:** the tools the agents act through — **telemetry-mcp** (pull + featurize live windows, plus a
seasonal profile) and **azureml-mcp** (score a feature vector against the **local** Isolation Forest) —
each a small **FastMCP** server (the standalone `fastmcp` library) over **Streamable HTTP**, with clean
demo logs via a shared launcher. The `azureml` server loads `local_model/` and scores **in-process** —
no managed endpoint.

**Before you run this:** `config.py`, `topology.py`, the trained `local_model/` (prompt 04), and the
`fastmcp` library installed (`uv add fastmcp`).

---

### Paste into GitHub Copilot Chat

```
Create two flat FastMCP servers using the standalone fastmcp library (from fastmcp import FastMCP —
NOT mcp.server.fastmcp), each runnable standalone and serving over Streamable HTTP. Each:
mcp = FastMCP(<name>); tools are decorated @mcp.tool() and return plain dicts (type any optional arg
as `str | None = None` / `int | None = None` so schema generation is happy); end with
if __name__=="__main__": import mcp_runtime; mcp_runtime.run_quiet(mcp, "<key>").

Also create mcp_runtime.py — one shared launcher run_quiet(mcp, name) so both log cleanly:
- serve Streamable HTTP at /mcp:
  mcp.run(transport="http", host=config.MCP_HOST, port=config.MCP_PORTS[name], path="/mcp",
          stateless_http=True, show_banner=False, log_level="warning",
          uvicorn_config={"access_log": False})
- before running, quiet the noise: set the "asyncio" logger to CRITICAL (mutes the benign Windows
  ProactorEventLoop ConnectionResetError on stateless client disconnect) and set "mcp", "uvicorn",
  "uvicorn.access", "uvicorn.error", "sse_starlette" to WARNING.
- print one startup line: f"{name}-mcp -> {config.mcp_url(name)}" with flush=True.

telemetry_server.py  (port key "telemetry") — queries Application Insights. Build a LogsQueryClient
with config.get_credential() and query the RESOURCE scope:
client.query_resource(config.appinsights_resource_id(), kql, timespan=timedelta(minutes=...)) so the
classic table names (requests/dependencies) resolve. Scope every query to the topology
(`where cloud_RoleName in (<topology.SERVICES>)` / dependencies `where target in
(<topology.DEPENDENCY_TARGETS>)`). Time windows are "minutes ago" bounds. Tools:
- query_kql(kql, timespan_minutes=60)
- featurize(service, since_minutes=10, until_minutes=0): return the live feature vector for one
  service in topology.FEATURES order -> {service, features:{p50,p95,errRate,reqRate,dep_p95,
  hourofday,dayofweek}}. dep_p95 = the service's slowest leaf dependency p95; hourofday/dayofweek from
  the stamped customDimensions (fall back to the window's most recent timestamp).
- featurize_all(since_minutes=10, until_minutes=0): featurize() for every service in topology.SERVICES,
  returned as a list (this is the fan-out input).
- seasonal_profile(service, hour): the historical p95 distribution for that service at that hour-of-day
  over a long lookback -> {service, hour, typical_p95, high_p95, bins}. CRITICAL: filter to
  `where tostring(customDimensions["sample.kind"]) == "healthy"` so a live spike at this hour can never
  inflate its own "typical for this hour" baseline (which would make the Baseline agent wrongly
  suppress the real anomaly).

azureml_server.py  (port key "azureml") — scores against the LOCAL model in-process (no endpoint).
- Observability: at startup configure OpenTelemetry once — a TracerProvider with a
  BatchSpanProcessor + AzureMonitorTraceExporter(connection_string=config.appinsights_connection_string())
  and Resource service.name="azureml-mcp", then tracer = trace.get_tracer("azureml-mcp").
- Lazy-load local_model/ once: mlflow.sklearn.load_model("local_model"); read feature_order.json,
  feature_stats.json, decision_stats.json from that dir.
- score(features): accept a single feature dict or a list. UNWRAP the featurize envelope — if a dict
  has a "features" key, use that inner dict — then order each row by topology.FEATURES (never score an
  all-zeros vector by mistake). Wrap the whole call in a span
  `with tracer.start_as_current_span("azureml.score") as span:` so EVERY score call is an OTel span in
  App Insights. Compute decision = model.decision_function(X); map to a 0..1 anomaly score using the
  persisted decision_stats: z = (mean - decision)/std; score = sigmoid(z - 2) (so normals ~0.12, the
  ambiguous band ~0.5, clear anomalies ~0.9+). is_anomaly = model.predict(X) == -1. top_features =
  the 3 features whose standardized value deviates most from feature_stats mean. Return
  {results:[{score, is_anomaly, top_features:[{feature, value, contribution}]}]}, one per row. Set span
  attributes from the result (aml.max_score, aml.any_anomaly, aml.rows) and record_exception + ERROR on
  failure.
- list_models(): if config.ml_client() is available, ml_client.models.list("anomaly-iforest") ->
  [{name, version}] newest first; otherwise return the local model path. (Wrap in try/except.)
Both servers are read-only. The score spans appear in App Insights `dependencies`
(cloud_RoleName="azureml-mcp") — show them live as proof the agents' scoring is itself observable.
```

---

### Quick check
`python azureml_server.py` prints one clean line — `azureml-mcp -> http://127.0.0.1:8104/mcp` — and
serves there (Ctrl+C to stop); no banner, no per-request spam. `python telemetry_server.py` does the
same on 8101. You'll start both together with the next prompt.

➡️ Next: **`06_serve_mcp.md`**.
