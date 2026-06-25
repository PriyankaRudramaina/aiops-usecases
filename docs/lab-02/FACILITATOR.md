# Facilitator Guide — Lab 03: Event Correlation, Dedup & Alert Grouping

For the instructor. Your job is to make the **operational payoff** land: one incident should be **one
page, not four hundred** — and the system must do that *without* hiding a second, unrelated incident.
Participants then **build it themselves** from the prompts. Total time ≈ 60–75 min (≈20 demo, ≈40
build, ≈15 discuss).

> **Pre-flight (do BEFORE the session):** run prompts 00–06 once so the embeddings deployment exists,
> the **Teams Workflows webhook** and **GitHub PAT/repo** are wired in `.env`, the three MCP servers
> start cleanly, and a test `draft_teams` / `create_ticket` actually lands. Use a **throwaway channel
> and repo** — every run posts for real.

---

## 1. The business problem (set the pain — 3 min)

> It's 20:12. A single SQL dependency inside `payment-service` starts timing out. Within 90 seconds the
> monitoring stack fires **384 alerts** — payment latency, checkout 5xx, frontend 5xx, dependency
> failures — and the on-call's phone becomes a strobe light. Somewhere in those 384 pages is the one
> that says "payments-sql-db timeout." Nobody can find it.

Ask the room: *"You just got 400 pages in two minutes. What do you actually do? And how confident are
you that they're all the same thing?"* Let them sit in it — that doubt is why people stop trusting the
pager.

## 2. How we resolve this today (traditional — 3 min)

- Eyeball the flood, mentally group by service and time, copy-paste-dedup under pressure.
- Maybe a static "alert grouping" rule that's brittle and was written for last quarter's topology.
- The trap: either you **under-group** (400 tickets, alert fatigue) or **over-group** (merge two real
  incidents into one and miss an outage). Both erode trust.

## 3. How Agentic AI resolves it (the modern approach — 4 min)

Three correlation strategies run **in parallel**, each catching what the others miss, then a merge
resolves disagreement:
- **Temporal** — alerts that burst together within ~60 s.
- **Topological** — alerts on services connected on the dependency graph (`topology-mcp`).
- **Textual** — alerts with similar signatures, grouped by **Azure OpenAI embeddings** (cosine).
- **Merge+Dedup** reconciles the three views, collapses duplicates, and picks the **origin** (deepest +
  earliest node). **Narrator** writes the story and emits **one** notification (Teams card + GitHub
  issue). **Grouping memory** means an operator's split/merge correction is respected next time.

**The payoff:** 384 raw alerts → **one** incident that names where it started — and two *unrelated*
faults still come out as **two** incidents, not one.

## 4. Architecture

```mermaid
flowchart TB
  subgraph See["What participants see"]
    NB["Notebook / web console<br/>(storm counter → one incident card, blast radius, links)"]
  end
  NB --> WF["Agent workflow<br/>3 correlators (concurrent) → Merge+Dedup → Narrator + split/merge gate"]
  WF -->|reasoning| LLM["Azure OpenAI — gpt-4o"]
  WF -->|tools over MCP / Streamable HTTP| MCP{{"MCP servers"}}
  MCP --> TEL["telemetry-mcp<br/>get_alert_stream · textual_clusters (embeddings)"]
  MCP --> TOP["topology-mcp<br/>are_connected · walk_upstream"]
  MCP --> NOT["notify-mcp<br/>create_ticket · draft_teams"]
  TEL -->|KQL, resource scope| AI[("Application Insights")]
  GEN["generate_data.py"] -->|error_storm| AI
  NOT -->|1 issue| GH[("GitHub Issues")]
  NOT -->|1 card| TM[("Teams channel")]
  WF <-->|recall / remember| MEM[(".groupings.json")]
```

The service topology the storm echoes through (same as lab-01/02):

```mermaid
flowchart LR
  FE["frontend-web  (echo)"] --> CO["checkout-api  (echo)"]
  CO --> PAY["payment-service  (first echo)"]
  CO --> INV["inventory-service  (control)"]
  PAY --> SQL["payments-sql-db  (ORIGIN)"]
  PAY --> GW["payment-gateway"]
  INV --> ISQL["inventory-sql-db"]
```

## 5. Project structure (what each file is)

Everything is **built from the prompts** in `prompts/` — nothing is pre-written.

| File | Role | Built by |
|------|------|----------|
| `provision/` | Azure provisioning (PowerShell, reuse-first, + embeddings) | prompt 00 |
| `config.py` | settings + credential + embeddings client + Teams/GitHub config | prompt 01 |
| `topology.py` | the service graph + `are_connected` + `depth_of` | prompt 01 |
| `generate_data.py` | the `error_storm` (+ optional second fault) | prompt 02 |
| `sample_signals.py` | the raw storm you show first | prompt 03 |
| `telemetry/topology/notify_server.py`, `mcp_runtime.py` | the MCP tools | prompt 04 |
| `serve_mcp.py` | start all three servers | prompt 05 |
| `grouping_memory.py` | split/merge corrections (local JSON) | prompt 06 |
| `correlation_lab.ipynb` | build correlators → workflow → UI live | prompts 07–09 |
| `agents.py` / `workflow.py` / `app.py` | the standalone extraction | after the notebook |

## 6. Demo beats (run-of-show)

1. **Set the pain** (§1) — project the storm; ask "what do you do with 400 pages?"
2. **See the storm** — run the notebook's *Step A* (`sample_signals`). Walk the signatures: the origin
   (`payments-sql-db` Sql.Timeout) and the three echoes climbing the path; inventory silent. Land: *all
   384 are one incident.* **Now hand it to the team.**
3. **The reveal** — run *Steps 7–9*. Narrate as it streams: the three correlators run **at once**, the
   merger collapses **384 → 1** and names the origin, the Narrator emits **one** GitHub issue + **one**
   Teams card. Show the "suppressed 383 alerts" badge and the blast radius lighting up.
4. **The proof** — re-generate with `--second-fault inventory` and re-run: now **two** incidents, two
   origins. "It suppresses noise; it does not hide outages."
5. **Hand off to build** — "Now you build it. Same prompts I just used are in `prompts/`."

**Pause points & questions to pose:**
- After Step A: *"Which single alert would you have wanted? How long to find it in 384?"*
- After the collapse: *"Three strategies agreed here. When would temporal alone be fooled? When would
  topological?"* (lead-in to the ensemble discussion)
- After two-faults: *"What guardrail stops it from merging everything into one tidy — but wrong —
  incident?"* (the merge keeps groups only one strategy joined separate; memory respects your splits)

**Anticipated Q&A:**
- *"Why three strategies, not one?"* — each is blind to different echoes; the merge resolves
  disagreement. Disable one (prompt 10) and watch grouping degrade.
- *"Why embeddings for textual?"* — message signatures vary in wording; cosine on embeddings groups
  "POST /charge timed out" with "payment charge timeout" that string-match would miss.
- *"Why exactly one notify?"* — re-emitting per alert *is* the storm. The single-emit guardrail is the
  whole value; the agents call notify once per final incident, never per alert.

**Common pitfalls (rehearse to avoid live):**
- Wire and **test the Teams webhook + GitHub PAT before the session**; a 403 on stage kills the
  payoff. Use a **throwaway channel + repo**; close stray issues after.
- Assign **`Cognitive Services OpenAI User`** on the OpenAI resource (needed for embeddings too).
- Generate each case **once** and run within ~10 min (stacked windows blur the storm).
- `grouping_memory.forget_all()` resets memory between rehearsals.
- Allow 1–3 min App Insights ingestion lag before correlating.
