# Lab 01 — Automated Root Cause Analysis (Agentic AIOps)

> **You build this lab from prompts.** Nothing here is pre-written code — every Python file and
> the agent/workflow/UI are *composed* by running the prompts in `prompts/` with **GitHub Copilot**.
> Practice the build once beforehand and it will run smoothly in front of participants.

## What you'll build

A multi-agent RCA team that, when checkout starts failing, walks the service topology, queries
Application Insights, correlates a deployment, and produces an **evidence-backed root cause** —
behind a human approval gate. The teaching point is the **operational payoff**: *symptom ≠ cause*,
and a 40-minute war room becomes a 10-second autonomous investigation.

## How this lab works

1. **You run the prompts in order** (Copilot Chat in VS Code). Each prompt generates one piece.
2. The foundation pieces become files in this folder; the **agent → workflow → UI** is built
   **inside the notebook** (`rca_lab.ipynb`), where each step is *prompt → fill the cell → run it*.
3. You **see it work** at each step — the agents reason, call MCP tools, and land the verdict.

## Build sequence (prompts/)

| # | Prompt | Produces |
|---|--------|----------|
| 00 | `00_provision_azure.md` | PowerShell scripts → provision Log Analytics + App Insights + Azure OpenAI (gpt-4o), write `.env` |
| 01 | `01_config_and_topology.md` | `config.py`, `topology.py` |
| 02 | `02_generate_data.md` | `generate_data.py` (synthetic telemetry with the RCA fingerprint) |
| 03 | `03_sample_signals.md` | `sample_signals.py` (the 7 annotated signals you show first) |
| 04 | `04_mcp_servers.md` | `telemetry_server.py`, `topology_server.py`, `deployments_server.py` |
| 05 | `05_serve_mcp.md` | `serve_mcp.py` (start all three over Streamable HTTP) |
| 06 | `06_agents.md` | the 3 agents — **built in the notebook** |
| 07 | `07_workflow.md` | the orchestration + HITL + tool-call trace — **in the notebook** |
| 08 | `08_ui.md` | the visible console (topology graph, trace, before/after) — **in the notebook** |
| 09 | `09_run_and_prove.md` | run end-to-end, then re-point the fault to prove it *reasons* |

## Run it (after building)

```powershell
python generate_data.py --fault bad_deploy --fast-forward   # once; wait ~1-2 min for ingestion
python serve_mcp.py                                          # leave running in its own terminal
# open rca_lab.ipynb and run it, OR (after extraction) uvicorn app:app
```

## Prerequisites

PowerShell 7+ with the Az modules, Azure CLI (`az login`), Python 3.12, and an Azure subscription
with **Azure OpenAI access**. You already know Microsoft Agent Framework (agents, tools, MCP
servers) — this lab is about *assembling* them to solve a real SRE problem.

See **`FACILITATOR.md`** for the teaching script (the story, the demo beats, what to say).
