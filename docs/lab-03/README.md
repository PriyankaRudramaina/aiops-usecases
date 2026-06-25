# Lab 02 — Anomaly Detection & Dynamic Baselining (Agentic AIOps)

> **You build this lab from prompts.** Nothing here is pre-written code — every Python file, the
> ML model, and the agent/workflow/UI are *composed* by running the prompts in `prompts/` with
> **GitHub Copilot**. Practice the build once beforehand and it will run smoothly in front of
> participants.
>
> Self-contained: this lab re-builds its own foundation. If you already did **lab-01**, prompt 00 is
> reuse-first — it keeps your resource group + App Insights + Azure OpenAI as-is.

## What you'll build

A detection team that learns a **seasonal, multivariate baseline** (an **Isolation Forest** trained
**locally** with scikit-learn), scores live telemetry against it **in-process**, and triages anomalies
with a human gate **only for the ambiguous ones**. The teaching point is the **operational payoff**: a
static threshold is wrong twice a day — it pages at 2 a.m. for a normal batch window and misses a slow
midday creep. A learned baseline flags the real spike and the creep, **suppresses the high-but-expected
reading**, and — once you tell it "that one's fine" — **stops asking**.

> **No Azure ML.** The model is tiny, so we fit it locally and the `azureml-mcp` server scores it
> in-process — **no workspace, no managed endpoint, no compute quota, no hourly billing**. (An optional
> Azure ML endpoint path is still in the repo behind `USE_LOCAL_SCORING = False`.)

## How this lab works

1. **You run the prompts in order** (Copilot Chat in VS Code). Each prompt generates one piece.
2. The foundation + model + MCP pieces become files in this folder; the **agent → workflow → UI**
   is built **inside the notebook** (`anomaly_lab.ipynb`), each step *prompt → fill the cell → run it*.
3. You **see it work**: the Detectors score in parallel, the Baseline agent suppresses the batch-hour
   reading, the Triager ranks, and memory auto-resolves a repeat.

## Build sequence (prompts/)

| # | Prompt | Produces |
|---|--------|----------|
| 00 | `00_provision_azure.md` | PowerShell (reuse-first) → Log Analytics + App Insights + Azure OpenAI, write `.env` |
| 01 | `01_config_and_topology.md` | `config.py`, `topology.py` (+ `FEATURES`) |
| 02 | `02_generate_data.md` | `generate_data.py` (seasonal healthy + spike + leak + seasonal-normal, tagged `sample.kind`) |
| 03 | `03_sample_signals.md` | `sample_signals.py` (the static-threshold tension + annotated scores) |
| 04 | `04_train_local.md` | `featurize.py` (healthy-only), `train_local.py` → fits + saves `local_model/` |
| 05 | `05_mcp_servers.md` | `telemetry_server.py` (featurize/seasonal), `azureml_server.py` (in-process `score`), `mcp_runtime.py` |
| 06 | `06_serve_mcp.md` | `serve_mcp.py` (start both over Streamable HTTP) |
| 07 | `07_pattern_memory.md` | `pattern_memory.py` (confirm/dismiss → auto-resolve) |
| 08 | `08_agents.md` | Detector / Baseline / Triager — **built in the notebook** |
| 09 | `09_workflow.md` | concurrent fan-out + selective HITL + memory — **in the notebook** |
| 10 | `10_ui.md` | the live anomaly feed + Confirm/Dismiss — **in the notebook** |
| 11 | `11_run_and_prove.md` | run end-to-end; prove suppression + memory auto-resolve |

## Run it (after building)

```powershell
python generate_data.py --fault healthy --hours 24 --fast-forward   # training data (once), tagged healthy
python train_local.py                                               # fit + save local_model/
python generate_data.py --fault slow_dependency --fast-forward      # a live anomaly to score
python serve_mcp.py                                                 # leave running in its own terminal
# open anomaly_lab.ipynb and run it
```

> No managed endpoint, so nothing bills by the hour. When completely done,
> `pwsh provision/99_teardown.ps1` removes the App Insights + Azure OpenAI resources.

## Prerequisites

PowerShell 7+ with the Az modules, Azure CLI (`az login`), Python 3.12, and an Azure subscription with
**Azure OpenAI** access (for the gpt-4o agents). The ML model is trained and scored **locally** with
scikit-learn — no Azure ML access required. You already know Microsoft Agent Framework — this lab is
about *assembling* it with a real ML model to solve a real SRE problem.

See **`FACILITATOR.md`** for the teaching script — the story, the demo beats, and a detailed
**"reading the live anomaly feed"** section so you can narrate the output to students.
