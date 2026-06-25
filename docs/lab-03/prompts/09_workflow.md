# Prompt 09 — Wire the workflow (concurrent fan-out → baseline → selective HITL + memory)

**Goal:** run the Detectors **concurrently** (one per service, fast), apply the Baseline adjustment,
let the Triager rank — then page a human **only for the ambiguous band**, checking **pattern memory**
first so known patterns auto-resolve. Built in a notebook cell (becomes `workflow.py`).

**Before you run this:** the agents from prompt 09 exist; MCP servers running; the live fault data
generated; `pattern_memory.py` importable.

---

### Paste into GitHub Copilot Chat

```
Using the Microsoft Agent Framework, write notebook code that orchestrates the Detector/Baseline/
Triager agents as a CONCURRENT-fan-out then SEQUENTIAL-triage workflow with a SELECTIVE human gate
and pattern memory. Make the process visible.

1. Tool-call trace — subclass FunctionMiddleware (from agent_framework import FunctionMiddleware,
   FunctionInvocationContext) with `async def process(self, context, call_next)`: read the tool name
   from context.function.name and args from context.arguments, `await call_next()`, then read
   context.result; print/record a line like "<agent> -> <tool>(<args>) -> <short result>". Attach it
   per agent via Agent(..., middleware=[ToolTrace(agent_name)]) so every score/featurize call is visible.

2. run_detection(on_step) — async. Open the telemetry + azureml MCP tools with contextlib.AsyncExitStack,
   then:
   - CONCURRENT fan-out: for every service in topology.SERVICES, schedule
     detector.run(f"Score service {svc} for the last 10 minutes."); gather them with asyncio.gather so
     all services score in parallel. on_step("Detector:"+svc, text) as each returns.
   - For each detector result, run baseline.run(...) with the service + raw score + hourofday to get the
     seasonal adjustment; on_step("Baseline:"+svc, text).
   - triage_out = await triager.run("Here are the scored + baseline-adjusted services:\n" + combined);
     on_step("Triager", triage_out.text). Return parse_triage(triage_out.text).

3. parse_triage(text) — extract the Triager's fenced ```json into a dict (anomalies, dropped, summary);
   fall back gracefully if absent.

4. Selective HITL + memory — for each anomaly with band=="ambiguous"/decision_needed:
   - build fp = pattern_memory.fingerprint(service, top_feature, adjusted_score, hourofday) and check
     pattern_memory.auto_resolution(fp). If it returns ("suppress", rec) -> AUTO-RESOLVE: print
     "auto-resolved (dismissed before by {by} at {at})", do NOT page. If ("escalate", rec) -> fast-track
     as confirmed. If (None, None) -> ask the human: present the anomaly (service, score, top_features)
     and accept Confirm / Dismiss (ipywidgets buttons if available, else input()); then
     pattern_memory.remember(fp, "confirmed"/"dismissed", at=<iso now>) and append an audit line
     (timestamp, service, adjusted_score, decision) to .audit.log.
   Clear anomalies (band high) are reported as notifications; clear normals are dropped silently.

5. Run it: define on_step to print "== <label> ==\n<text>", then
   result = await run_detection(on_step); print the ranked anomalies, what was dropped, and any
   auto-resolutions. Note: this connects to MCP servers over HTTP (no subprocess), so top-level await
   works in the notebook.
```

---

### You should get
The Detectors light up in parallel (all services scored at once), the Baseline agent pulls down the
batch-hour reading, and the Triager hands you a ranked list — the spike and the creep flagged, the
seasonal-normal **suppressed**, `inventory-service` dropped, and only the genuinely ambiguous case at
the Confirm/Dismiss gate. Dismiss one, and `.patterns.json` now remembers it.

➡️ Next: **`10_ui.md`** makes the feed visual.
