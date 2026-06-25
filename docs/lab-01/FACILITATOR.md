# Facilitator Guide — Lab 01: Automated Root Cause Analysis

For the instructor. Your job is to make the **operational payoff** land: *symptom ≠ cause*, and SRE
toil becomes an autonomous, evidence-backed investigation. Participants then **build it themselves**
from the prompts. Total time ≈ 60–75 min (≈20 demo, ≈40 build, ≈15 discuss).

---

## 1. The business problem (set the pain — 3 min)

> It's Friday, 20:00, peak traffic. At 20:12 a routine release ships `payment-service v2.4.1`. Within
> three minutes, customers see checkout **spinning and failing** — about 1 in 5 checkouts erroring.
> The pager screams **checkout-api**. Revenue is leaking by the minute.

Ask the room: *"Your pager says checkout-api. Is that where you start fixing? How long before you
actually know what's wrong?"* Let them sit in it.

## 2. How we resolve this today (traditional SRE — 3 min)

- Page on-call → spin up a war room → 8 dashboards across services.
- Manually hop service to service, eyeballing latency and errors, trying to remember what deployed.
- The trap: **the alarm is on checkout-api, but checkout is innocent** — the real fault is a SQL
  dependency two hops down, inside payment-service. Someone eventually correlates the 20:12 deploy.
- **Time-to-root-cause: 30–45 minutes of toil**, under pressure, at the worst possible time.

## 3. How Agentic AI resolves it (the modern approach — 4 min)

A small team of agents does the triage the way a senior SRE would — but in seconds, and it shows
its work:
- **Triage** confirms the symptom (checkout-api, p95 1858 ms, 19% errors).
- **RCA** walks *downstream* through the topology, compares the faulty window to a healthy baseline,
  and finds the buried cause: `payments-sql-db` jumped **53 ms → 1500 ms**.
- **Validator** confirms `inventory-service` stayed healthy (so it's localized), correlates the
  **v2.4.1** deploy, scores confidence, and packages the evidence.
- A human **acknowledges or escalates** — the agent *diagnosed*; the human *decides*. Nothing is
  changed automatically (RCA is read-only).

**40-minute war room → ~10-second evidence-backed verdict.** No trained ML model — just reasoning
over telemetry and tools. (When *not* to use ML is part of the lesson.)

## 4. Architecture

```mermaid
flowchart TB
  subgraph See["What participants see"]
    NB["Notebook / web console<br/>(topology graph, tool-call trace, before/after, verdict)"]
  end
  NB --> WF["Agent workflow<br/>Triage → RCA → Validator + human gate"]
  WF -->|reasoning| LLM["Azure OpenAI — gpt-4o"]
  WF -->|tools over MCP / Streamable HTTP| MCP{{"MCP servers (read-only)"}}
  MCP --> TEL["telemetry-mcp"]
  MCP --> TOP["topology-mcp"]
  MCP --> DEP["deployments-mcp"]
  TEL -->|KQL, resource scope| AI[("Application Insights")]
  GEN["generate_data.py"] -->|synthetic telemetry| AI
  DEP --> DJ[(".deploys.json")]
```

The service topology the agents reason over:

```mermaid
flowchart LR
  FE["frontend-web"] --> CO["checkout-api  (SYMPTOM)"]
  CO --> PAY["payment-service"]
  CO --> INV["inventory-service  (healthy control)"]
  PAY --> SQL["payments-sql-db  (CAUSE)"]
  PAY --> GW["payment-gateway"]
  INV --> ISQL["inventory-sql-db"]
```

## 5. Project structure (what each file is)

Everything is **built from the prompts** in `prompts/` — nothing is pre-written.

| File | Role | Built by |
|------|------|----------|
| `provision/` | Azure provisioning (PowerShell) | prompt 00 |
| `config.py` | settings + one Azure credential + MCP URLs | prompt 01 |
| `topology.py` | the service graph + walks | prompt 01 |
| `generate_data.py` | synthetic telemetry with the fingerprint | prompt 02 |
| `sample_signals.py` | the 7 annotated signals you show first | prompt 03 |
| `telemetry/topology/deployments_server.py` | the read-only MCP tools | prompt 04 |
| `serve_mcp.py` | start all three servers | prompt 05 |
| `rca_lab.ipynb` | build agents → workflow → UI live | prompts 06–08 |
| `agents.py` / `workflow.py` / `app.py` | the standalone extraction | after the notebook |

## 6. Demo beats (run-of-show)

1. **Set the pain** (§1) — project the incident; ask "where do you start?"
2. **See the signal** — run the notebook's *Step A* (`sample_signals`). Walk the 7 records aloud:
   checkout screaming (symptom), payment also slow, **inventory flat** (control), **payments-sql-db
   53 → 1500** (smoking gun), the **v2.4.1 deploy**, the timeout. Land: *symptom ≠ cause, three hops
   apart.* **Now hand it to the agent.**
3. **The reveal** — run *Steps 6–8*. Narrate as it streams: Triage scopes → RCA walks downstream and
   finds the SQL → Validator confirms inventory healthy + correlates the deploy + scores ~0.9. Show
   the topology lighting up and the before/after contrast.
4. **The payoff** — "40 minutes of war room, in ten seconds — with the evidence to back it." Then the
   **acknowledge/escalate** gate: *the agent diagnosed; you decide.*
5. **Hand off to build** — "Now you build it. Same prompts I just used are in `prompts/`."

**Pause points & questions to pose:**
- After Step A: *"Which of these would you have checked first? How long to connect them manually?"*
- After RCA: *"Notice it went downstream, not to the loudest alarm. Why does that matter?"*
- After the verdict: *"Where would a single agent have been enough? Where did the Validator earn its place?"*
- On HITL: *"Why does RCA only diagnose — why not auto-rollback here?"* (read-only by design; action
  comes with stronger gates in later capabilities.)

**Anticipated Q&A:**
- *"Is the LLM just guessing?"* — No: every claim cites a telemetry query or the deploy record; you
  see the tool calls in the trace.
- *"Why no ML model?"* — RCA is reasoning + retrieval; a trained model adds cost, not signal here.
- *"Will it work on our systems?"* — Yes if your services emit requests/dependencies to App Insights;
  the topology and tools are what you'd adapt. (That's the *prove it reasons* step — move the fault.)

**Common pitfalls (rehearse to avoid live):**
- Generate data **once** per session and run within ~10 min (stale/stacked windows blur the contrast).
- Assign yourself **`Cognitive Services OpenAI User`** on the OpenAI resource (AAD data-plane), or
  the agents 401.
- Keep `serve_mcp.py` running in its own terminal; restart it if you change a server file.
- Allow 1–3 min App Insights ingestion lag before querying.
