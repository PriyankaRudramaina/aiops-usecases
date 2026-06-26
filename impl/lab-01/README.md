# Lab 01 — Automated Root Cause Analysis (Agentic AIOps)

A self-contained, **fully working** reference implementation of an agentic RCA lab. A
Triage → RCA → Validator agent team walks an e-commerce service topology, queries Application
Insights, correlates a deployment, and produces an **evidence-backed root cause** behind a human
approval gate.

**Teaching point:** *symptom ≠ cause.* The pager screams `checkout-api`, but the real fault is a SQL
dependency two hops down (`payments-sql-db`, 53 → 1500 ms) caused by a `payment-service v2.4.1`
deploy. A ~40-minute war room becomes a ~10-second autonomous investigation — no ML model, just
reasoning over telemetry and read-only tools.

> This folder is **self-contained**: everything it needs lives here, with no dependency on anything
> outside `impl/lab-01`.

---

## Architecture

```
Notebook (rca_lab.ipynb)
  → Agent workflow: Triage → RCA → Validator + human gate
      → reasoning: Azure OpenAI (gpt-5.1)
      → tools over MCP / Streamable HTTP (read-only):
          telemetry-mcp  → Application Insights (KQL)
          topology-mcp   → the service graph
          deployments-mcp → .deploys.json
  generate_data.py → synthetic telemetry → Application Insights
```

Service topology the agents reason over:

```
frontend-web → checkout-api (SYMPTOM)
  checkout-api → payment-service → payments-sql-db (CAUSE), payment-gateway
  checkout-api → inventory-service (healthy control) → inventory-sql-db
```

---

## Prerequisites

- **PowerShell 7+** with Az modules: `Az.Accounts, Az.Resources, Az.OperationalInsights,
  Az.ApplicationInsights, Az.CognitiveServices`
- **Azure CLI** (`az login`) and an Azure subscription with **Azure OpenAI access** (gpt-5.1)
- **Python 3.12** and **[uv](https://docs.astral.sh/uv/)**
- `Connect-AzAccount` + `az login` completed

---

## Setup

```powershell
# 1. Python environment (from impl/lab-01)
uv sync

# 2. Provision Azure + write .env  (see provision/)
pwsh provision/00_check_prereqs.ps1
pwsh provision/01_provision.ps1
pwsh provision/02_write_dotenv.ps1        # writes .env
#    then assign yourself the "Cognitive Services OpenAI User" role on the OpenAI account
```

> **Model note:** the agents use **gpt-5.1** (model version `2025-11-13`). The Azure OpenAI **API
> version** is a separate value set in `provision/parameters.psd1` / `.env` — confirm one supported
> in your region before provisioning.

---

## Run

```powershell
# 1. Emit the synthetic incident (once per session; wait ~1–2 min for ingestion)
uv run python generate_data.py --fault bad_deploy --fast-forward

# 2. Start the three read-only MCP servers (leave running in its own terminal)
uv run python serve_mcp.py

# 3. Open rca_lab.ipynb on the project .venv kernel and run:
#    Step A (see the signal) → agents → workflow → UI
```

Expected verdict: cause = **payments-sql-db / payment-service**, symptom = checkout-api, inventory
healthy, deploy **v2.4.1** correlated.

### Prove it reasons (move the fault)

```powershell
uv run python generate_data.py --fault slow_dependency --slow-target inventory-sql-db --fast-forward
```
Re-run the workflow + UI cells — the verdict now blames **inventory**, with no code change.

---

## Pitfalls

- **Generate data once per session and run within ~10 minutes** — repeated generation stacks
  backdated windows and blurs the 53 → 1500 contrast.
- Assign yourself **`Cognitive Services OpenAI User`** on the OpenAI account, or the agents 401.
- Keep `serve_mcp.py` running in its own terminal; restart it if you change a server file.
- Allow **1–3 min** App Insights ingestion lag before querying.

---

## Teardown

```powershell
pwsh provision/99_teardown.ps1            # add -PurgeOpenAI to purge the soft-deleted account
```
