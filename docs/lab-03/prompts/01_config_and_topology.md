# Prompt 01 — config.py & topology.py

**Goal:** the two small files everything else imports — settings/credential, and the service graph
(the same e-commerce checkout topology as lab-01) plus the model's feature vector.

**Before you run this:** `.env` exists (from prompt 00). This repo is a **uv** project — add Python
deps with `uv add`, NOT `pip install` (a later `uv sync` would wipe ad-hoc pip installs, and the
`.venv` here ships without pip). Foundation deps:
`uv add python-dotenv azure-identity azure-monitor-query azure-monitor-opentelemetry-exporter pandas`.
The local-ML deps (`uv add scikit-learn mlflow joblib`) are added in prompt 04.

---

### Paste into GitHub Copilot Chat

```
Create two flat, self-contained Python files (no packages, no classes unless trivial).

config.py — load the lab configuration from .env (use python-dotenv; load .env from this folder
if present else search upward). Provide:
- MCP_HOST = "127.0.0.1"; MCP_PORTS = {"telemetry":8101,"azureml":8104};
  mcp_url(name) -> f"http://{MCP_HOST}:{MCP_PORTS[name]}/mcp".
- AML_MODEL_NAME = "anomaly-iforest" (the local model folder is local_model/).
- force_azure_routing() -> raise if OPENAI_API_KEY is set (we route to Azure OpenAI only).
- functions returning required env vars (raise a clear error if missing):
  appinsights_connection_string(), appinsights_resource_id();
  azure_openai_endpoint(); azure_openai_deployment() default "gpt-4o";
  azure_openai_api_version() default "2024-10-21".
- get_credential() -> a cached azure.identity.DefaultAzureCredential (one shared credential for the
  chat client, the KQL client, and the OpenTelemetry exporter).

topology.py — the e-commerce checkout graph (identical to lab-01):
  frontend-web -> checkout-api -> {payment-service -> [payments-sql-db (SQL), payment-gateway (HTTP)],
                                   inventory-service -> inventory-sql-db (SQL)}
Provide:
- NODES: dict name->kind where kind is "service" | "sql" | "external".
- EDGES: list of (caller, callee, type) with type "HTTP" or "SQL".
- SERVICES = service nodes; DEPENDENCY_TARGETS = sql + external nodes.
- get_topology() -> {"nodes":[...], "edges":[...], "services":[...]}.
- walk_downstream(service) and walk_upstream(service) -> BFS list of {name,kind,depth,type,via},
  nearest hop first; raise KeyError on an unknown node.
- FEATURES = ["p50","p95","errRate","reqRate","dep_p95","hourofday","dayofweek"] — the model's input
  vector column order (used by featurization, training, and scoring so they always agree).
```

---

### Quick check
`python -c "import config; print(config.mcp_url('azureml'))"` prints `http://127.0.0.1:8104/mcp`;
`python -c "import topology; print(topology.FEATURES)"` prints the 7 feature columns.

➡️ Next: **`02_generate_data.md`**.
