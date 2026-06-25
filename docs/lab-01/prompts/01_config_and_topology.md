# Prompt 01 — config.py & topology.py

**Goal:** the two small files everything else imports — settings/credential, and the service graph.

**Before you run this:** `.env` exists (from prompt 00). This repo is a **uv** project — add Python
deps with `uv add`, NOT `pip install` (a later `uv sync` would wipe ad-hoc pip installs, and the
`.venv` here ships without pip). Foundation deps:
`uv add python-dotenv azure-identity azure-monitor-query azure-monitor-opentelemetry-exporter`.

---

### Paste into GitHub Copilot Chat

```
Create two flat, self-contained Python files (no packages, no classes unless trivial).

config.py — load the lab configuration from .env (use python-dotenv; load .env from this folder
if present else search upward). Provide:
- MCP_HOST = "127.0.0.1"; MCP_PORTS = {"telemetry":8101,"topology":8102,"deployments":8103};
  mcp_url(name) -> f"http://{MCP_HOST}:{MCP_PORTS[name]}/mcp".
- force_azure_routing() -> raise if OPENAI_API_KEY is set (we route to Azure OpenAI only).
- functions returning required env vars (raise a clear error if missing):
  appinsights_connection_string(), appinsights_resource_id();
  azure_openai_endpoint(); azure_openai_deployment() default "gpt-4o";
  azure_openai_api_version() default "2024-10-21".
- get_credential() -> a cached azure.identity.DefaultAzureCredential (one shared credential for
  the chat client, the KQL client, and the exporter).

topology.py — the e-commerce checkout graph:
  frontend-web -> checkout-api -> {payment-service -> [payments-sql-db (SQL), payment-gateway (HTTP)],
                                   inventory-service -> inventory-sql-db (SQL)}
Provide:
- NODES: dict name->kind where kind is "service" | "sql" | "external".
- EDGES: list of (caller, callee, type) with type "HTTP" or "SQL".
- SERVICES = service nodes; DEPENDENCY_TARGETS = sql + external nodes.
- get_topology() -> {"nodes":[...], "edges":[...], "services":[...]}.
- walk_downstream(service) and walk_upstream(service) -> BFS list of {name,kind,depth,type,via},
  nearest hop first; raise KeyError on an unknown node.
```

---

### Quick check
`python -c "import topology; print(topology.walk_downstream('checkout-api'))"` lists
payment-service, inventory-service, then payments-sql-db, payment-gateway, inventory-sql-db.

➡️ Next: **`02_generate_data.md`**.
