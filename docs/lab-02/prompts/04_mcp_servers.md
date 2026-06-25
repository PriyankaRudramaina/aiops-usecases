# Prompt 04 — the three MCP servers (telemetry + topology + notify)

**Goal:** the tools the agents act through — **telemetry-mcp** (pull the storm + embedding clusters),
**topology-mcp** (connectivity for topological correlation), and **notify-mcp** (the single real emit:
a GitHub Issue + a Teams card) — each a small **FastMCP** server (the standalone `fastmcp` library)
over **Streamable HTTP**, with clean demo logs via a shared launcher.

**Before you run this:** `config.py`, `topology.py`, the storm in App Insights, and
`uv add fastmcp httpx`.

---

### Paste into GitHub Copilot Chat

```
Create three flat FastMCP servers using the standalone fastmcp library (from fastmcp import FastMCP —
NOT mcp.server.fastmcp), each runnable standalone and serving over Streamable HTTP. Each:
mcp = FastMCP(<name>); tools are decorated @mcp.tool() and return plain dicts (type any optional arg
as `str | None = None` / `int | None = None`); end with
if __name__=="__main__": import mcp_runtime; mcp_runtime.run_quiet(mcp, "<key>").

Also create mcp_runtime.py — one shared launcher run_quiet(mcp, name) so all log cleanly:
- serve Streamable HTTP at /mcp:
  mcp.run(transport="http", host=config.MCP_HOST, port=config.MCP_PORTS[name], path="/mcp",
          stateless_http=True, show_banner=False, log_level="warning",
          uvicorn_config={"access_log": False})
- before running, set the "asyncio" logger to CRITICAL (mutes the benign Windows ProactorEventLoop
  ConnectionResetError) and "mcp","uvicorn","uvicorn.access","uvicorn.error","sse_starlette" to WARNING.
- print one startup line: f"{name}-mcp -> {config.mcp_url(name)}" with flush=True.
(In fastmcp 3.x host/port/stateless_http move from the constructor to run(); transport "http" IS
Streamable HTTP and its default path is already /mcp.)

telemetry_server.py  (port key "telemetry") — queries Application Insights. Build a LogsQueryClient
with config.get_credential() and query the RESOURCE scope:
client.query_resource(config.appinsights_resource_id(), kql, timespan=timedelta(minutes=...)) so
classic table names resolve. Scope every query to topology.SERVICES. Tools:
- query_kql(kql, timespan_minutes=60)
- get_alert_stream(since_minutes=15, until_minutes=0): union exceptions and failed requests
  (requests | where success==false) over the window, project timestamp, cloud_RoleName as service,
  name, resultCode, problem=coalesce(tostring(type), tostring(resultCode)); COLLAPSE identical
  (service, problem, name) into one signature with count, first_ts, last_ts. Return
  {total, signatures:[{service, problem, name, count, first_ts, last_ts}]} ordered by first_ts. (total
  is the raw count; signatures is the compact ~10-20 row view the agents reason over.)
- textual_clusters(since_minutes=15, until_minutes=0, threshold=0.82): call get_alert_stream, build a
  signature string per row ("{service} {problem} {name}"), embed them with config.embeddings_client()
  (model=config.azure_openai_embed_deployment()), cluster greedily by cosine similarity >= threshold,
  and return [{cluster_id, members:[signature_index...], label}]. (This is the Textual correlator's tool.)

topology_server.py  (port key "topology") — wraps topology.py: get_topology(), walk_upstream(service),
walk_downstream(service), are_connected(a, b), depth_of(service).

notify_server.py  (port key "notify") — the SINGLE real emit; the only outward action in this lab.
Use httpx. Tools:
- create_ticket(title, body, labels=None): POST https://api.github.com/repos/{config.github_repo()}/issues
  with headers Authorization: Bearer {config.github_token()}, Accept: application/vnd.github+json, and
  json {title, body, labels}. Return {ok, number, html_url}. On error return {ok:False, error}.
- draft_teams(title, text, facts=None): POST an Adaptive Card to config.teams_webhook_url() — body
  {"type":"message","attachments":[{"contentType":"application/vnd.microsoft.card.adaptive",
  "content":{"type":"AdaptiveCard","version":"1.4","body":[ a TextBlock title (bold, large), a TextBlock
  text, and a FactSet from facts (e.g. Origin, Affected services, Suppressed alerts) ]}}]}. Return
  {ok, status}. On error return {ok:False, error}.
Keep both idempotent-friendly and side-effect-explicit; these are the only tools that change anything
outside the lab.
```

---

### Quick check
`python notify_server.py` prints one clean line — `notify-mcp -> http://127.0.0.1:8105/mcp`. With the
servers running you can sanity-check the emit from a Python shell:
`create_ticket("[test] storm", "ignore")` opens a GitHub issue and returns its `html_url`;
`draft_teams("[test]","hello")` drops a card in your channel. Delete the test issue afterwards.

➡️ Next: **`05_serve_mcp.md`**.
