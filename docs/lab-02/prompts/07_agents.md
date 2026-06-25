# Prompt 07 — Build the correlation agents

**Goal:** create the agent team — **three concurrent Correlators (Temporal / Topological / Textual)
→ Merge+Dedup → Narrator** — that collapses the storm into one narrated incident. Built in a
**notebook cell** (it becomes `agents.py` later).

**Before you run this:** `config.py`, `topology.py`, `grouping_memory.py` exist; the three MCP servers
are running (`python serve_mcp.py`); the storm is generated; `az login` is done. Install the notebook
deps with `uv add agent-framework-core agent-framework-openai ipywidgets ipykernel` — do **NOT**
install the `agent-framework` meta-package (its `[all]` extras pull `agent-framework-azure-ai-search`,
unsatisfiable `azure-search-documents` pin). Run the notebook on the project **`.venv`** kernel.

---

### Paste into GitHub Copilot Chat

```
Using the Microsoft Agent Framework (agent_framework), write code for a notebook cell that creates the
event-correlation agents for an e-commerce checkout platform. Read settings from config.py
(force_azure_routing, azure_openai_*, get_credential, mcp_url).

1. Chat client — call config.force_azure_routing() first, then build ONE client:
   from agent_framework.openai import OpenAIChatCompletionClient
   client = OpenAIChatCompletionClient(model=config.azure_openai_deployment(),
            azure_endpoint=config.azure_openai_endpoint(),
            api_version=config.azure_openai_api_version(),
            credential=config.get_credential())
   (Forces Azure routing — do NOT use AzureOpenAIChatClient and do NOT pass an api_key.)

2. MCP tools over Streamable HTTP — for "telemetry", "topology", "notify" create
   from agent_framework import MCPStreamableHTTPTool
   tool = MCPStreamableHTTPTool(name=<name>, url=config.mcp_url(<name>), approval_mode="never_require")

3. Five agents with from agent_framework import Agent, Agent(client=..., name=..., instructions=..., tools=[...]):
   All correlators first call telemetry get_alert_stream to get {total, signatures}. Each proposes
   groupings over the COMPACT signatures (index them 0..n) and returns a fenced ```json
   {strategy, groups:[[signature_index,...], ...], rationale}. The three use DIFFERENT evidence:
   - Temporal correlator (tools: telemetry) — group signatures whose [first_ts,last_ts] windows
     overlap / fall within ~60s of each other (one root fires a burst).
   - Topological correlator (tools: telemetry, topology) — group signatures whose services are
     connected on the graph: use are_connected(a,b) / walk_upstream to test if two alerting services
     sit on the same dependency path.
   - Textual correlator (tools: telemetry) — call telemetry textual_clusters and group signatures by
     the returned embedding clusters (similar problem/name signatures = same incident).
   - Merge+Dedup agent (tools: topology) — take the three groupings, reconcile them (union groups that
     overlap in >=2 strategies; keep separate those only one strategy joined), collapse duplicates, and
     for each final incident pick the ORIGIN = the member service that is DEEPEST (topology.depth_of)
     and EARLIEST (min first_ts). Output a fenced ```json {incidents:[{origin, services:[...],
     member_signature_indexes:[...], raw_alert_count, suppressed_count}]}. Do NOT call notify.
   - Narrator agent (tools: notify) — for EACH final incident write a human title, a one-paragraph
     story (what failed, where it started, how it cascaded, blast radius), and the facts (origin,
     affected services, suppressed_count); then emit ONCE per incident: notify create_ticket(title,
     body) AND notify draft_teams(title, text, facts). Return the incident objects with the returned
     ticket html_url. (The single emit per incident is the guardrail — never loop notify per alert.)

   The MCP tools are async context managers — enter them with contextlib.AsyncExitStack before
   building the agents. Agents run with: response = await agent.run(message); text = response.text.

Keep it flat and readable (no classes beyond what the framework needs). Add a short comment above each
agent explaining its role to an SRE.
```

---

### You should get
A cell that, after entering the MCP tool contexts, gives you `temporal`, `topological`, `textual`,
`merger`, `narrator` agents bound to the gpt-4o client and the MCP tools.

**Quick check:** run one correlator —
`resp = await temporal.run("Correlate the last 15 minutes of alerts."); print(resp.text)` — and you
should see it call `get_alert_stream` and return a grouping JSON.

➡️ Next: **`08_workflow.md`** runs the three concurrently, merges, narrates, and emits once — with the
HITL split/merge gate + grouping memory.
