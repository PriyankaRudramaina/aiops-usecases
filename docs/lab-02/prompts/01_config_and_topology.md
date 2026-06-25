# Prompt 01 — config.py & topology.py

**Goal:** the two small files everything else imports — settings/credential (now including the
**embeddings** deployment and the **Teams + GitHub** notify config), and the service graph (the same
e-commerce checkout topology as lab-01/02).

**Before you run this:** `.env` exists (from prompt 00, incl. the manual `TEAMS_WEBHOOK_URL` /
`GITHUB_TOKEN` / `GITHUB_REPO`). This repo is a **uv** project — add Python deps with `uv add`, NOT
`pip install`. Foundation deps:
`uv add python-dotenv azure-identity azure-monitor-query azure-monitor-opentelemetry-exporter`.
The notify/embeddings HTTP calls use `uv add httpx` (added in prompt 04).

---

### Paste into GitHub Copilot Chat

```
Create two flat, self-contained Python files (no packages, no classes unless trivial).

config.py — load the lab configuration from .env (use python-dotenv; load .env from this folder
if present else search upward). Provide:
- MCP_HOST = "127.0.0.1"; MCP_PORTS = {"telemetry":8101,"topology":8102,"notify":8105};
  mcp_url(name) -> f"http://{MCP_HOST}:{MCP_PORTS[name]}/mcp".
- force_azure_routing() -> raise if OPENAI_API_KEY is set (we route to Azure OpenAI only).
- functions returning required env vars (raise a clear error if missing):
  appinsights_connection_string(), appinsights_resource_id();
  azure_openai_endpoint(); azure_openai_deployment() default "gpt-4o";
  azure_openai_embed_deployment() default "text-embedding-3-small";
  azure_openai_api_version() default "2024-10-21".
- notify config (raise a clear, friendly error naming the missing manual step if absent):
  teams_webhook_url(); github_token(); github_repo().
- get_credential() -> a cached azure.identity.DefaultAzureCredential (shared by the chat client, the
  embeddings client, and the KQL client).
- embeddings_client() -> a cached openai.AzureOpenAI built from azure_openai_endpoint(),
  azure_openai_api_version(), and an azure_ad_token_provider derived from get_credential()
  (get_bearer_token_provider(cred, "https://cognitiveservices.azure.com/.default")). Import openai
  lazily inside the function. (Used by telemetry-mcp.textual_clusters for embeddings.)

topology.py — the e-commerce checkout graph (identical to lab-01/02):
  frontend-web -> checkout-api -> {payment-service -> [payments-sql-db (SQL), payment-gateway (HTTP)],
                                   inventory-service -> inventory-sql-db (SQL)}
Provide:
- NODES: dict name->kind where kind is "service" | "sql" | "external".
- EDGES: list of (caller, callee, type) with type "HTTP" or "SQL".
- SERVICES = service nodes; DEPENDENCY_TARGETS = sql + external nodes.
- get_topology() -> {"nodes":[...], "edges":[...], "services":[...]}.
- walk_downstream(service), walk_upstream(service) -> BFS list of {name,kind,depth,type,via},
  nearest hop first; raise KeyError on an unknown node.
- are_connected(a, b) -> True if a is reachable from b or b from a along the directed edges (used by
  the Topological correlator to test if two alerting services belong to the same fault path).
- depth_of(service) -> the hop distance from frontend-web (used to pick the deepest origin on merge).
```

---

### Quick check
`python -c "import config; print(config.mcp_url('notify')); print(config.azure_openai_embed_deployment())"`
prints `http://127.0.0.1:8105/mcp` and `text-embedding-3-small`; `python -c "import topology;
print(topology.are_connected('checkout-api','payments-sql-db'))"` prints `True`.

➡️ Next: **`02_generate_data.md`**.
