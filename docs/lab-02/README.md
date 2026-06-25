# Lab 03 — Event Correlation, Deduplication & Alert Grouping (Agentic AIOps)

> **You build this lab from prompts.** Nothing here is pre-written code — every Python file and the
> agent/workflow/UI are *composed* by running the prompts in `prompts/` with **GitHub Copilot**.
> Practice the build once beforehand and it will run smoothly in front of participants.
>
> Self-contained: this lab re-builds its own foundation. If you already did **lab-01/02**, prompt 00
> is reuse-first — it keeps your resource group + App Insights + Azure OpenAI and only adds a
> **text-embedding** deployment.

## What you'll build

A correlation team that takes an alert **storm** — hundreds of pages from one incident echoing across
the topology — and collapses it into **one** narrated incident, emitted **once** (a real Teams card +
a real GitHub issue). Three strategies run **concurrently** — **temporal**, **topological**, and
**textual** (Azure OpenAI embeddings) — a **Merge+Dedup** agent reconciles them and picks the origin,
and a **Narrator** writes the story. The teaching point: *one sentence instead of four hundred pages*,
**without** hiding a second, unrelated incident.

## How this lab works

1. **You run the prompts in order** (Copilot Chat in VS Code). Each prompt generates one piece.
2. The foundation + MCP + memory pieces become files in this folder; the **correlators → workflow →
   UI** is built **inside the notebook** (`correlation_lab.ipynb`), each step *prompt → fill the cell →
   run it*.
3. You **see it work**: the storm counter races up, three strategies run in parallel, ~384 alerts
   collapse to one incident, and one notification goes out.

## Build sequence (prompts/)

| # | Prompt | Produces |
|---|--------|----------|
| 00 | `00_provision_azure.md` | PowerShell (reuse-first) → App Insights + Azure OpenAI gpt-4o + **text-embedding**; **manual** Teams webhook + GitHub PAT |
| 01 | `01_config_and_topology.md` | `config.py` (+ embeddings + Teams/GitHub), `topology.py` (+ `are_connected`/`depth_of`) |
| 02 | `02_generate_data.md` | `generate_data.py` (`error_storm` + optional `--second-fault inventory`) |
| 03 | `03_sample_signals.md` | `sample_signals.py` (the raw storm you show first) |
| 04 | `04_mcp_servers.md` | `telemetry_server.py` (+ `textual_clusters`), `topology_server.py`, `notify_server.py`, `mcp_runtime.py` |
| 05 | `05_serve_mcp.md` | `serve_mcp.py` (start all three over Streamable HTTP) |
| 06 | `06_grouping_memory.md` | `grouping_memory.py` (split/merge corrections) |
| 07 | `07_agents.md` | 3 correlators + Merge+Dedup + Narrator — **built in the notebook** |
| 08 | `08_workflow.md` | concurrent ensemble → merge → narrate → **single** emit — **in the notebook** |
| 09 | `09_ui.md` | storm counter → one incident card + Split/Merge — **in the notebook** |
| 10 | `10_run_and_prove.md` | one storm → one incident; two faults → two incidents |

## Run it (after building)

```powershell
python generate_data.py --fault error_storm --fast-forward     # ~384 raw alerts; wait ~1-2 min
python serve_mcp.py                                            # leave running in its own terminal
# open correlation_lab.ipynb and run it, OR (after extraction) uvicorn app:app
```

## Prerequisites

PowerShell 7+ with the Az modules, Azure CLI (`az login`), Python 3.12, an Azure subscription with
**Azure OpenAI** (a gpt-4o **and** a text-embedding deployment), a **Teams channel** (for the Power
Automate Workflows webhook), and a **GitHub repo + PAT** you manage. You already know Microsoft Agent
Framework — this lab is about *assembling* it to quiet an alert storm.

> notify-mcp does **real** emits every run (Teams card + GitHub issue) — use a **throwaway channel and
> repo** for rehearsals, and close stray issues afterward.

See **`FACILITATOR.md`** for the teaching script (the story, the demo beats, what to say).
