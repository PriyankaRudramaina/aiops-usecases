# Prompt 08 — Wire the workflow (concurrent ensemble → merge → narrate → single emit)

**Goal:** run the three correlators **concurrently**, merge their views into incident(s), narrate, and
emit **exactly one** notification per incident — with an optional **HITL split/merge** that the team
**remembers**. Built in a notebook cell (becomes `workflow.py`).

**Before you run this:** the agents from prompt 07 exist; MCP servers running; the storm generated;
`grouping_memory.py` importable.

---

### Paste into GitHub Copilot Chat

```
Using the Microsoft Agent Framework, write notebook code that orchestrates the correlation agents as a
CONCURRENT-ensemble then MERGE then NARRATE workflow, with a selective human split/merge gate and
grouping memory. Make the process visible.

1. Tool-call trace — subclass FunctionMiddleware (from agent_framework import FunctionMiddleware,
   FunctionInvocationContext) with `async def process(self, context, call_next)`: read context.function.name
   and context.arguments, await call_next(), read context.result; print/record "<agent> -> <tool>(<args>)
   -> <short result>". Attach per agent via Agent(..., middleware=[ToolTrace(name)]) so every query and
   the single notify call are visible.

2. Observability — OTel span per strategy. At module load, configure OpenTelemetry ONCE: a
   TracerProvider with Resource service.name="correlation-agents", a BatchSpanProcessor +
   AzureMonitorTraceExporter(connection_string=config.appinsights_connection_string()), then
   tracer = trace.get_tracer("correlation-agents"). (Same exporter the generator already uses; so each
   strategy's run becomes a span in App Insights — satisfies the "OTel spans per strategy" item.)

3. run_correlation(on_step) — async. Open the telemetry/topology/notify MCP tools with
   contextlib.AsyncExitStack, then:
   - CONCURRENT fan-out, each strategy inside its OWN span: define
     async def run_strategy(name, agent): with tracer.start_as_current_span(f"correlate.{name}") as span:
       out = await agent.run(task); span.set_attribute("strategy", name);
       span.set_attribute("group_count", <#groups parsed from out>); span.record_exception+ERROR on failure;
       return out
     then asyncio.gather(run_strategy("temporal",temporal), run_strategy("topological",topological),
     run_strategy("textual",textual)) where task = "Correlate the last 15 minutes of alerts."
     on_step(name, text) for each as it returns. (They are independent — concurrent, not sequential;
     each coroutine carries its own span so the three appear as sibling spans in App Insights.)
   - merge_out = await merger.run("Reconcile these three groupings into incidents:\n" + combined);
     on_step("Merge+Dedup", merge_out.text); incidents = parse_incidents(merge_out.text).
   - BEFORE narrating, apply grouping memory: for each pair of candidate groups the merger combined or
     split, call grouping_memory.recall(...); if it says "split" force them apart, if "merge" force them
     together (override the merger). on_step("Memory", what-was-respected).
   - narr_out = await narrator.run("Narrate and emit these incidents (one create_ticket + one
     draft_teams each):\n" + final_incidents); on_step("Narrator", narr_out.text).
   Return {raw_total, incident_count, incidents}.

4. parse_incidents(text) — extract the merger's fenced ```json {incidents:[...]} into a dict; fall back
   gracefully if absent.

5. HITL split/merge — after the result, present the incident(s) and offer the operator (ipywidgets if
   available, else input()): Accept, or Split incident X into two service groups, or Merge incidents
   X+Y. On Split -> grouping_memory.remember_split(group_a, group_b, at=<iso now>); on Merge ->
   grouping_memory.remember_merge(...); append an audit line (timestamp, action, services) to .audit.log.
   This is OPTIONAL — clear single-incident storms can just be Accepted.

6. Run it: define on_step to print "== <label> ==\n<text>", then
   result = await run_correlation(on_step); print("raw alerts:", result["raw_total"], "-> incidents:",
   result["incident_count"]); print each incident's origin, services, suppressed_count, and ticket url.
   Note: this connects to MCP servers over HTTP (no subprocess), so top-level await works in the notebook.

GUARDRAIL: notify is called exactly ONCE per final incident (inside the Narrator) — never per alert and
never per correlator. The whole point is to stop the storm, not echo it downstream.
```

---

### You should get
The three correlators light up **in parallel** (visible in the trace), the merger collapses ~384 raw
alerts to **one** incident with origin `payments-sql-db`/`payment-service`, the Narrator emits **one**
GitHub issue + **one** Teams card, and you get an optional Split/Merge gate whose decision lands in
`.groupings.json`.

➡️ Next: **`09_ui.md`** makes the collapse visual.
