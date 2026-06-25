# Facilitator Guide — Lab 02: Anomaly Detection & Dynamic Baselining

For the instructor. Your job is to make the **operational payoff** land: a static threshold is *wrong
twice a day*, and a learned, seasonal, multivariate baseline pages you **less, not more**. Participants
then **build it themselves** from the prompts. Total time ≈ 70–85 min (≈25 demo, ≈40 build, ≈15
discuss).

> **Local-model build.** This lab trains the Isolation Forest **locally** (scikit-learn) and scores it
> **in-process** inside the `azureml-mcp` server — no Azure ML workspace, no managed endpoint, no
> hourly billing, no compute quota required. (An optional Azure ML path still exists in the repo behind
> `USE_LOCAL_SCORING = False`, but the lab as taught is fully local.)

> **Pre-flight (do BEFORE the session):** run prompts 00–08 once so the model is trained
> (`local_model/` exists), both MCP servers start cleanly, and you've generated the **healthy training
> window** then a **live spike** and confirmed the feed renders correctly (see §7 — the spike must show
> **red/high**, not suppressed). Rehearse the full run once; it's fast.

---

## 1. The business problem (set the pain — 3 min)

> Your alert rule says *"page if `payment-service` p95 > 600 ms."* Last night it paged at **02:00** —
> but 600 ms is *normal* during the nightly batch window, so on-call got dragged out of bed for
> nothing. Today at **noon** the same service crept to **550 ms** — already abnormal for midday — and
> the rule said *nothing*, so the slowdown ran for an hour before anyone noticed.

Ask the room: *"Same metric, same service. One reading pages you for nothing; the other should page
you and doesn't. How do you write a threshold that knows the difference?"* Let them sit in it — you
can't, with a single number.

## 2. How we resolve this today (traditional — 3 min)

- One static threshold per metric, hand-set, rarely re-tuned.
- It can't encode *time-of-day* ("600 ms is fine at 2 a.m., not at noon") or *combinations* (latency
  **and** errors **and** dependency time moving together).
- So teams either set it loose (miss real incidents) or tight (drown in false pages at 2 a.m.). Both
  erode trust in the pager. **Alert fatigue is the disease; the threshold is the cause.**

## 3. How Agentic AI resolves it (the modern approach — 4 min)

A trained model learns "normal for this metric, at this time, in combination"; a small agent team
scores live telemetry against it and decides what reaches a human:
- **Detector ×N** (concurrent) — each scores one service's feature vector against the **local Isolation
  Forest** (via the `azureml-mcp` `score` tool), returning an anomaly score + the contributing features.
- **Baseline** — supplies seasonal context: a high-but-expected reading (the 2 a.m. batch window) gets
  its score pulled **down** and suppressed.
- **Triager** — merges and ranks; clear anomalies pass straight through, clear normals are dropped,
  and **only the ambiguous mid-band** asks a human (Confirm/Dismiss). **Pattern memory** means a
  pattern you've already judged auto-resolves next time — the detector *learns from you*.

**The payoff:** the real spike and the slow creep are caught, the 2 a.m. batch window stops paging,
and repeats resolve themselves. Fewer false pages, no missed creeps — a detector that earns trust.

## 4. Architecture

```mermaid
flowchart TB
  subgraph See["What participants see"]
    NB["Notebook / web console<br/>(live anomaly feed, scores, contributing features, Confirm/Dismiss)"]
  end
  NB --> WF["Agent workflow<br/>Detector ×N (concurrent) → Baseline → Triager + selective human gate"]
  WF -->|reasoning| LLM["Azure OpenAI — gpt-4o"]
  WF -->|tools over MCP / Streamable HTTP| MCP{{"MCP servers (read-only)"}}
  MCP --> TEL["telemetry-mcp<br/>featurize · seasonal_profile"]
  MCP --> AML["azureml-mcp<br/>score (in-process) · list_models"]
  TEL -->|KQL, resource scope| AI[("Application Insights")]
  AML -->|loads| MODEL[["local_model/<br/>Isolation Forest (scikit-learn)"]]
  GEN["generate_data.py"] -->|synthetic telemetry<br/>tagged healthy / live| AI
  TRAIN["train_local.py"] -->|featurize healthy → fit → save| MODEL
  WF <-->|recall / remember| MEM[(".patterns.json")]
```

The service topology the agents reason over (same as lab-01):

```mermaid
flowchart LR
  FE["frontend-web"] --> CO["checkout-api"]
  CO --> PAY["payment-service  (seasonal batch window)"]
  CO --> INV["inventory-service  (healthy control)"]
  PAY --> SQL["payments-sql-db  (spike target)"]
  PAY --> GW["payment-gateway"]
  INV --> ISQL["inventory-sql-db"]
```

## 5. Project structure (what each file is)

Everything is **built from the prompts** in `prompts/` — nothing is pre-written.

| File | Role | Built by |
|------|------|----------|
| `provision/` | Azure provisioning (PowerShell, reuse-first: App Insights + Azure OpenAI) | prompt 00 |
| `config.py` | settings + one credential + MCP URLs | prompt 01 |
| `topology.py` | the service graph + walks + `FEATURES` | prompt 01 |
| `generate_data.py` | seasonal healthy + spike + leak + seasonal-normal telemetry (tagged `sample.kind`) | prompt 02 |
| `sample_signals.py` | the static-threshold tension + annotated scores | prompt 03 |
| `featurize.py` | export the **healthy** per-(service, minute) feature table from App Insights | prompt 04 |
| `train_local.py` | fit the Isolation Forest locally, save `local_model/` (+ feature/decision stats) | prompt 04 |
| `telemetry_server.py`, `azureml_server.py`, `mcp_runtime.py` | the read-only MCP tools (`azureml` scores in-process) | prompt 05 |
| `serve_mcp.py` | start both servers | prompt 06 |
| `pattern_memory.py` | confirm/dismiss → auto-resolve (local JSON) | prompt 07 |
| `anomaly_lab.ipynb` | build agents → workflow → UI live | prompts 08–10 |
| `agents.py` / `workflow.py` / `app.py` | the standalone extraction | after the notebook |

## 6. Demo beats (run-of-show)

1. **Set the pain** (§1) — the 2 a.m. false page vs the noon miss. Ask "how do you threshold that?"
2. **See the signal** — run the notebook's *Step A* (`sample_signals`). Walk the tension pair aloud,
   then the live scores: spike 0.94, creep 0.79, inventory 0.05, the batch reading raw 0.58 →
   adjusted 0.20. Land: *the same p95 means different things at different hours.* **Now hand it to the
   team.**
3. **The reveal** — run *Steps 9–11*. Narrate with §7 in front of you: the Detectors score **all
   services at once**, the Baseline pulls down the 2 a.m. reading, the Triager ranks — spike & creep
   in red, inventory dropped, the batch reading **grey, not red**. The one ambiguous case hits the
   **Confirm/Dismiss** gate.
4. **Prove the baseline** — re-run the seasonal-normal case at `--at-hour 12`: the *same* p95 now flags
   red. Same model, seasonal verdict. "This is what a static threshold can't do."
5. **Prove the memory** — **Dismiss** the ambiguous case, re-inject it, re-run: *auto-resolved, no
   page.* Open `.patterns.json` and show what the team learned.
6. **Hand off to build** — "Now you build it. Same prompts I just used are in `prompts/`."

**Pause points & questions to pose:**
- After Step A: *"Which of these would your current alert rule get wrong?"*
- After the Baseline suppression: *"The model scored it high — why did we still not page? Where does
  the seasonal judgement live?"*
- After memory auto-resolves: *"What did we just trade away? (A human's one-time judgement, reused.)
  When is that dangerous?"* (Good lead-in to drift/retraining in later labs.)

---

## 7. Reading the live anomaly feed (so you can narrate it)

This is the screen you'll be explaining. Read it **left to right, one row per service**. Here's a
correct `slow_dependency` run at hour 12 (yours will vary slightly — see "what's stable" below):

```
Anomaly feed
service           score              adjusted                                  is_anomaly  top features        band
payment-service   ███████░ 0.86      0.86                                      True        dep_p95, p95, p50   high
checkout-api      ██████░░ 0.74      0.74                                      True        errRate, p95, p50   ambiguous
frontend-web                                          dropped (clear normal)
inventory-service                                     dropped (clear normal)
```

### What each column means

- **service** — the service this row scored. Only the four *services* are scored
  (`frontend-web`, `checkout-api`, `payment-service`, `inventory-service`); the SQL/gateway
  dependencies show up *inside* a service's features as `dep_p95`, not as their own rows.
- **score** (bar + number) — the **model's raw anomaly score, 0..1**. This comes straight from the
  Isolation Forest: higher = more unusual versus the learned healthy baseline. This is the *objective*
  number — it does **not** know about time-of-day on its own.
- **adjusted** — the score **after the Baseline agent applies seasonal context**. If the Baseline
  suppressed it, the cell reads `raw → adjusted (seasonal: expected at this hour)` and the row turns
  **grey**. If nothing was suppressed, adjusted == raw.
- **is_anomaly** — the model's own boolean (`True` when the Isolation Forest isolates the point as an
  outlier). Treat it as a second opinion alongside the score; occasionally a borderline score sits near
  the model's internal cut-line, so score and is_anomaly can disagree at the margin — that's expected.
- **top features** — the features that drove the score, most influential first. This is your
  *explainability*: `dep_p95` leading means "a downstream dependency is slow," `errRate` leading means
  "requests are failing," `p95` means "this service itself is slow." Use these to tell the *story* of
  the anomaly, not just its size.
- **band** — the **Triager's classification** of the adjusted score, which drives the colour and the
  action:

| band | colour | adjusted score | what happens |
|------|--------|----------------|--------------|
| **high** | red | > 0.75 | clear anomaly → notify, **no human needed** |
| **ambiguous** | amber | 0.35 – 0.75 | **pages a human** → Confirm / Dismiss |
| **low** | green | < 0.35 | clear normal → **dropped** (listed as "dropped (clear normal)") |
| **suppressed** | grey | (raw was high, Baseline pulled it down) | high-but-expected → **not paged** |

### The two stages, made explicit (this is the whole lesson)

There are **two independent judgements** on every row, and separating them is the point of the lab:

1. **The model** answers *"is this unusual compared to normal?"* → the **score** column. It is
   multivariate (latency + errors + dependency time together) but the demo's hero is that it's also
   **seasonal** — `hourofday` is one of its features, so it already knows 600 ms is normal at 2 a.m.
2. **The Baseline agent** answers *"is this unusual reading actually expected for THIS hour?"* → the
   **adjusted** column. It calls `seasonal_profile(service, hour)` and, if the live p95 sits inside the
   historically-typical band for that hour, pulls the score down and marks the row **grey/suppressed**.

When you see a **grey row with `raw → adjusted`**, say: *"The model flagged it, but the Baseline agent
recognised it as the nightly batch window — high, but expected — so it's suppressed, not paged. That's
the 2 a.m. false page we killed."*

### The human gate (the amber row)

Below the feed, any **ambiguous** row that wasn't auto-resolved from memory renders a **Confirm /
Dismiss** control:

```
Human gate — ambiguous cases
checkout-api — adjusted score 0.48, top feature errRate
[ Confirm ]  [ Dismiss ]
checkout-api: confirmed remembered. fingerprint = checkout-api|errRate|mid|business
```

- **Confirm** = "yes, this is a real anomaly" → remembered as `confirmed`; next time this pattern
  appears it **auto-escalates**.
- **Dismiss** = "this is fine, stop asking" → remembered as `dismissed`; next time it **auto-resolves,
  no page**.
- The **fingerprint** (`service | top_feature | score_band | hour_bucket`) is deliberately *coarse* so a
  near-repeat matches. Read it aloud: "`checkout-api`, driven by `errRate`, mid-band score, business
  hours." That's the bucket the team's decision is stored against.
- Every click also appends a line to `.audit.log` (who decided what, when).

### The memory panel

`show_memory()` lists everything the team has taught the detector across runs (fingerprint, decision,
who, when). On the **second** run of the same pattern this is where you point and say *"it didn't ask
this time — it remembered."*

### What's stable vs. what varies (so a live run never surprises you)

The Detector/Baseline/Triager are **LLM agents**, so phrasing and exact numbers shift run to run. Know
which parts are solid:

- **Stable (model-driven):** the **score** and **is_anomaly** columns and the **top features** — these
  come from the Isolation Forest and the deterministic `featurize`/`score` tools. The spike service
  will reliably score high with `dep_p95`/`p95` on top; `inventory-service` will reliably score low.
- **Softer (LLM-driven):** the exact **adjusted** value, the **band** wording, and which single case
  lands in the ambiguous gate. The Triager occasionally bands a borderline service differently between
  runs. That's fine — narrate the *mechanism* ("clear-high passes, clear-low drops, the middle asks a
  human"), not a specific number.

### Sanity check — is this output CORRECT? (read this before you teach)

A correct `slow_dependency` run **must** show the spike service (`payment-service`, driven by
`dep_p95`) as **red/high — NOT grey/suppressed and NOT dropped.** If you ever see the real spike
**suppressed to ~0 or dropped as "low"** (as can happen if the seasonal baseline got polluted), the
fix is a clean reload of the baseline:

```powershell
python generate_data.py --fault healthy --hours 24 --fast-forward   # rebuild the healthy baseline
python train_local.py                                               # retrain on healthy-only data
python generate_data.py --fault slow_dependency --fast-forward      # fresh live spike
```

Why this works: telemetry is tagged `sample.kind = "healthy" | "live"`, and both `train_local.py` and
`seasonal_profile` use **healthy-tagged data only** — so a spike can never inflate its own
"normal-for-this-hour" baseline. If you rehearse many times, the healthy tag keeps the baseline clean
without a full teardown.

---

## 8. Anticipated Q&A

- *"Why Isolation Forest, not AutoML?"* — unsupervised, multivariate, cheap low-latency scoring the
  agent calls repeatedly; we have no labels. AutoML is for the forecasting labs where a labeled target
  exists.
- *"Why train locally instead of an Azure ML endpoint?"* — the model is tiny, so a managed endpoint is
  needless cost/quota; we fit it in seconds and score it in-process. The architecture is identical from
  the agent's point of view — it calls the `score` MCP tool either way (flip `USE_LOCAL_SCORING` to go
  back to a managed endpoint).
- *"Why not Azure AI Anomaly Detector?"* — it's **retiring (1 Oct 2026)** and closed to new resources;
  a self-owned Isolation Forest is durable and transparent.
- *"If the model is already seasonal (hourofday is a feature), why do we need the Baseline agent?"* —
  great question. The model handles seasonality *statistically*; the Baseline agent makes the seasonal
  reasoning **explicit and auditable** ("expected for 02:00, here's the typical range") and is a safety
  net that pulls down any residual elevation. It's the difference between a number and an explanation.
- *"Is the model just a black box?"* — no: every flag carries the **top contributing features**, and
  you see the `featurize`/`score` tool calls in the trace.

## 9. Common pitfalls (rehearse to avoid live)

- **Regenerate the healthy window, then `train_local.py`, *before* generating any fault** — the model
  must learn the batch seasonality from clean data or the suppression beat won't fire. If you change
  the healthy data, retrain.
- **The real spike must read red, not grey** — see §7's sanity check. This is the #1 thing that makes
  the output confusing if the baseline is polluted.
- **Restart `serve_mcp.py` after editing any server or retraining** — the running process holds the old
  code / old model in memory.
- Assign **`Cognitive Services OpenAI User`** on the OpenAI account (for the gpt-4o agents). No AML role
  is needed in local mode.
- Generate each case **once** and run within ~10 min; `pattern_memory.forget_all()` resets memory
  between rehearsals.
- Allow 1–3 min App Insights ingestion lag before scoring.
- **No billing to clean up** in local mode (no endpoint). If you used the optional Azure ML path,
  delete the endpoint after (`provision/99_teardown.ps1`).
