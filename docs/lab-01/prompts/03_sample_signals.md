# Prompt 03 — sample_signals.py

**Goal:** the curated, annotated fingerprint you show participants **first** — so they understand
the problem in the data before the agent gets a chance to find it.

---

### Paste into GitHub Copilot Chat

```
Create sample_signals.py — a flat file holding 7 curated, annotated RCA telemetry signals and a
show() that prints them, plus as_html() for rich inline rendering in a notebook.

SIGNALS (list of dicts: signal, healthy, faulty, note) — use these exact stories:
1. checkout-api (requests): healthy "p95 483 ms, 0% errors" / faulty "p95 1858 ms, 19% errors" /
   note: THE ALARM — the symptom everyone sees.
2. payment-service (requests): "p95 394 ms" / "p95 1782 ms" / note: also slow — cause, or victim?
3. inventory-service (requests): "p95 79 ms, 0% errors" / "p95 81 ms, 0% errors" /
   note: THE HEALTHY CONTROL — fault is localized, not systemic.
4. payments-sql-db (dependency, SQL): "p95 53 ms" / "p95 1500 ms" /
   note: THE SMOKING GUN — a SQL dependency two hops down went 30x slower.
5. inventory-sql-db (dependency, SQL): "p95 45 ms" / "p95 47 ms" /
   note: untouched — confirms the fault is on the PAYMENT path.
6. Deployment marker: "(none)" / "payment-service v2.4.1 @ 20:12 (PR-3471 optimize payment lookup)" /
   note: a change landed minutes before onset — the prime suspect.
7. Exception: "(none)" / "System.TimeoutException on checkout-api ('timed out after 1500ms')" /
   note: the user-facing symptom.

Also a TAKEAWAY string: symptom = checkout-api, cause = payments-sql-db slowed by the
payment-service v2.4.1 deploy, inventory proves it's localized — symptom != cause, three hops apart;
this is what the agent will figure out on its own.

show() prints a clean annotated list + the takeaway. as_html() returns an HTML table (healthy in
green, faulty in red) + the takeaway, for IPython.display in the notebook.
```

---

### Quick check
`python sample_signals.py` prints the 7 signals and the takeaway.

➡️ Next: **`04_mcp_servers.md`**.
