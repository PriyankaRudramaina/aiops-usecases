# Prompt 07 — Wire the workflow (orchestration + human gate + tool-call trace)

**Goal:** run the three agents as a team and **see them work** — stream each agent's reasoning *and*
each MCP tool call — then pause for a human acknowledge/escalate decision. Built in a notebook cell
(becomes `workflow.py`).

**Before you run this:** the agents from prompt 06 exist; MCP servers running; data generated.

---

### Paste into GitHub Copilot Chat

```
Using the Microsoft Agent Framework, write notebook code that orchestrates the Triage, RCA, and
Validator agents as a handoff->sequential team and makes the process visible.

1. Tool-call trace — subclass FunctionMiddleware (from agent_framework import FunctionMiddleware,
   FunctionInvocationContext) with `async def process(self, context, call_next)`: read the tool name
   from context.function.name and args from context.arguments, `await call_next()`, then read
   context.result; print/record a line like "<agent> -> <tool>(<args>) -> <short result>". Attach it
   per agent via Agent(..., middleware=[ToolTrace(agent_name)]) so each MCP tool call is visible.

2. run_team(task, on_step) — async. Open the three MCP tools with contextlib.AsyncExitStack, then:
   - triage_out = await triage.run(task); on_step("Triage", triage_out.text)
   - rca_out = await rca.run(task + "\n\nTriage:\n" + triage_out.text); on_step("RCA", rca_out.text)
   - val_out = await validator.run(task + "\n\nRCA:\n" + rca_out.text); on_step("Validator", val_out.text)
   Return val_out.text.

3. parse_verdict(text) — extract the Validator's fenced ```json block into a dict with
   title, symptom_service, cause_service, confidence, summary, correlated_deploy, evidence.
   Fall back gracefully if no JSON.

4. Human-in-the-loop — after the verdict, present it and accept an acknowledge/escalate decision
   (ipywidgets buttons if available, else input()); append an audit line (timestamp, cause,
   confidence, decision) to a local .audit.log. RCA is read-only — the decision takes no action.

5. Run it: define on_step to print "== <agent> ==\n<text>", then
   verdict = parse_verdict(await run_team("An anomaly fired on checkout-api: p95 spiked and ~19% of
   checkouts are failing. Find the root cause; compare the last 10 minutes vs 22-12 minutes ago.",
   on_step)); print the verdict.

Note: this connects to MCP servers over HTTP (no subprocess), so top-level await works in the notebook.
```

---

### You should get
The three agents stream their reasoning, you see each tool call in the trace, and you get a verdict
naming **payments-sql-db / payment-service** with `inventory-service` healthy and the **v2.4.1**
deploy correlated — then the acknowledge/escalate gate.

➡️ Next: **`08_ui.md`** makes it visual (topology graph + before/after).
