# Prompt 08 — Build the anomaly agents

**Goal:** create the agent team — **Detector (×N) → Baseline → Triager** — that scores live telemetry
against the model, adjusts for seasonality, and decides what (if anything) reaches a human. This is
built in a **notebook cell** (it becomes `agents.py` later).

**Before you run this:** `config.py`, `topology.py`, `pattern_memory.py` exist; both MCP servers are
running (`python serve_mcp.py`); the model is trained locally (`local_model/`, prompt 04); `az login`
is done. Install the notebook
deps with `uv add agent-framework-core agent-framework-openai ipywidgets ipykernel` — do **NOT**
install the `agent-framework` meta-package (its `[all]` extras pull `agent-framework-azure-ai-search`,
which has an unsatisfiable `azure-search-documents` pin). Run the notebook on the project **`.venv`**
kernel.

---

### Paste into GitHub Copilot Chat

```
Using the Microsoft Agent Framework (agent_framework), write code for a notebook cell that creates the
anomaly-detection agents for an e-commerce checkout platform. Read settings from config.py (functions:
azure_openai_endpoint(), azure_openai_deployment(), azure_openai_api_version(), get_credential(),
force_azure_routing(), mcp_url(name)).

1. Chat client — call config.force_azure_routing() first, then build ONE client:
   from agent_framework.openai import OpenAIChatCompletionClient
   client = OpenAIChatCompletionClient(model=config.azure_openai_deployment(),
            azure_endpoint=config.azure_openai_endpoint(),
            api_version=config.azure_openai_api_version(),
            credential=config.get_credential())
   (This forces Azure routing — do NOT use AzureOpenAIChatClient and do NOT pass an api_key.)

2. MCP tools over Streamable HTTP — for "telemetry" and "azureml" create
   from agent_framework import MCPStreamableHTTPTool
   tool = MCPStreamableHTTPTool(name=<name>, url=config.mcp_url(<name>), approval_mode="never_require")

3. Agents with from agent_framework import Agent, Agent(client=..., name=..., instructions=..., tools=[...]):
   - Detector (tools: telemetry, azureml) — for ONE service: call featurize(service) to get the live
     feature vector, then azureml score(features) to get {score, is_anomaly, top_features}; report the
     service, the anomaly score, is_anomaly, and the top contributing features. Do NOT decide whether
     to page — just score and explain. (We will run one Detector per service, concurrently.)
   - Baseline (tools: telemetry) — given a service + its raw score + the reading's hourofday, call
     seasonal_profile(service, hour); if the live p95 is within the historically-typical range for that
     hour (i.e. high-but-expected, like the nightly batch window), say the reading is EXPECTED and
     recommend pulling the effective score DOWN (suppress); otherwise leave it. Output the adjusted
     score and a one-line seasonal rationale.
   - Triager (tools: telemetry) — given all detector results + baseline adjustments, MERGE and DEDUP
     by service, RANK by adjusted score, and CLASSIFY each: adjusted >0.75 = clear anomaly (notify, no
     human); <0.35 = clear normal (drop); 0.35..0.75 = AMBIGUOUS (needs a human). Output a fenced
     ```json block: {anomalies:[{service, score, adjusted_score, is_anomaly, top_features, band,
     decision_needed}], dropped:[...], summary}. Do not call the endpoint itself — reason over what the
     Detectors already scored.

   The MCP tools are async context managers — enter them with contextlib.AsyncExitStack before
   building the agents. Agents run with: response = await agent.run(message); text = response.text.

Keep it flat and readable (no classes beyond what the framework needs). Add a short comment above each
agent explaining its role to an SRE.
```

---

### You should get
A cell that, after entering the MCP tool contexts, gives you `detector`, `baseline`, `triager` agents
bound to the gpt-4o client and the read-only MCP tools.

**Quick check:** run a single Detector —
`resp = await detector.run("Score service payment-service for the last 10 minutes."); print(resp.text)`
— and you should see it call `featurize` then `score` and report an anomaly score with top features.

➡️ Next: **`09_workflow.md`** runs the Detectors concurrently and adds the selective human gate +
pattern memory.
