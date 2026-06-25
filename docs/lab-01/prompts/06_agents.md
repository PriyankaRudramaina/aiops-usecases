# Prompt 06 — Build the three RCA agents

**Goal:** create the agent team — **Triage → RCA → Validator** — that will investigate the incident.
This is built in a **notebook cell** (it becomes `agents.py` later).

**Before you run this:** `config.py` and `topology.py` exist; the three MCP servers are running
(`python serve_mcp.py`); `az login` is done. Install the notebook deps with
`uv add agent-framework-core agent-framework-openai ipywidgets ipykernel` — do **NOT** install the
`agent-framework` meta-package: its `[all]` extras pull in `agent-framework-azure-ai-search`, which
has an unsatisfiable `azure-search-documents` pin and fails to resolve. Run the notebook on the
project **`.venv`** kernel (select it in Jupyter/VS Code) so it sees these packages.

---

### Paste into GitHub Copilot Chat

```
Using the Microsoft Agent Framework (agent_framework), write code for a notebook cell that
creates three root-cause-analysis agents for an e-commerce checkout platform. Read settings from
my local config.py (functions: azure_openai_endpoint(), azure_openai_deployment(),
azure_openai_api_version(), get_credential(), force_azure_routing(), mcp_url(name)).

1. Chat client — call config.force_azure_routing() first, then build ONE client:
   from agent_framework.openai import OpenAIChatCompletionClient
   client = OpenAIChatCompletionClient(model=config.azure_openai_deployment(),
            azure_endpoint=config.azure_openai_endpoint(),
            api_version=config.azure_openai_api_version(),
            credential=config.get_credential())
   (This forces Azure routing — do NOT use AzureOpenAIChatClient and do NOT pass an api_key.)

2. MCP tools over Streamable HTTP — for "telemetry", "topology", "deployments" create
   from agent_framework import MCPStreamableHTTPTool
   tool = MCPStreamableHTTPTool(name=<name>, url=config.mcp_url(<name>),
          approval_mode="never_require")
   (These servers are read-only.)

3. Three agents with from agent_framework import Agent, Agent(client=..., name=..., instructions=..., tools=[...]):
   - Triage  (tools: telemetry) — confirm the SYMPTOM only: call get_service_health for the last
     10 minutes, state which service alarmed (checkout-api), its p95 and error rate. Do not guess the cause.
   - RCA     (tools: telemetry, topology) — find the deepest abnormal node: walk_downstream("checkout-api"),
     compare get_dependency_latency for the faulty window (since_minutes=10, until_minutes=0) vs the
     baseline (since_minutes=22, until_minutes=12); identify the SQL dependency that jumped to ~1500ms;
     name the cause service and dependency with the healthy->faulty numbers as evidence.
   - Validator (tools: telemetry, deployments) — confirm inventory-service stayed healthy, call
     recent_deployments to correlate the change (expect payment-service v2.4.1), assign a confidence
     0..1, and output a fenced ```json block with: title, symptom_service, cause_service, confidence,
     summary, correlated_deploy{service,version,changeRef}, evidence[{node,healthy,faulty}].

   The MCP tools are async context managers — enter them with contextlib.AsyncExitStack before
   building the agents. Agents run with: response = await agent.run(message); text = response.text.

Keep it flat and readable (no classes beyond what the framework needs). Add a short comment above
each agent explaining its role to an SRE.
```

---

### You should get
A cell that, when run after entering the MCP tool contexts, gives you `triage`, `rca`, `validator`
agents bound to the gpt-4o client and the read-only MCP tools.

**Quick check:** run a single agent —
`resp = await triage.run("Investigate the checkout-api incident."); print(resp.text)` — and you
should see it call `get_service_health` and report checkout-api as the symptom.

➡️ Next: **`07_workflow.md`** wires them into a handoff→sequential team with the human gate and the
live tool-call trace.
