# Prompt 03 — sample_signals.py

**Goal:** the curated view you show participants **first** — the raw storm in all its noise — so the
room *feels the pain* (hundreds of pages, all the same incident) before the agents collapse it. The
punchline lands later: "one sentence instead of four hundred pages."

---

### Paste into GitHub Copilot Chat

```
Create sample_signals.py — a flat file holding a curated, annotated slice of an ALERT STORM and a
show() that prints it, plus as_html() for rich inline rendering in a notebook.

Top line: RAW_ALERT_COUNT = 384 — the total pages this one incident produced.

SIGNATURES (list of dicts: service, problem, name, count, first, last, note) — the distinct alert
signatures the storm collapses into (each repeated 'count' times in the raw stream). Use these exact
stories (counts illustrative, summing near RAW_ALERT_COUNT):
1. payments-sql-db | Sql.Timeout | "EXEC usp_GetPaymentMethods" | count 96 | 20:12:03 / 20:13:40 |
   note: THE ORIGIN — a SQL dependency began timing out; everything above is the echo.
2. payment-service | System.TimeoutException | "POST /charge" | count 120 | 20:12:05 / 20:13:42 |
   note: first echo — the owning service times out waiting on the SQL.
3. checkout-api | 503 | "POST /checkout" | count 121 | 20:12:07 / 20:13:44 |
   note: second echo — checkout fails because payment fails.
4. frontend-web | 500 | "GET /cart/submit" | count 44 | 20:12:09 / 20:13:45 |
   note: third echo — the user-facing 5xx; the loudest, the least informative.
5. inventory-service | (healthy) | "GET /stock" | count 0 | - / - |
   note: THE CONTROL — silent; the storm is confined to the payment path.

Also a TAKEAWAY string: all 384 pages are ONE incident echoing UP one dependency path
(payments-sql-db -> payment-service -> checkout-api -> frontend-web). The page count is noise; the
origin is the SQL timeout. This is what the agent team will collapse to a single narrated incident —
and it will tell you WHERE it started.

show() prints RAW_ALERT_COUNT, the annotated signatures (origin highlighted, echoes indented), and the
takeaway. as_html() returns an HTML table (origin in red, echoes in amber, control in green, with the
per-signature counts as little bars) + the takeaway, for IPython.display.
```

---

### Quick check
`python sample_signals.py` prints `RAW_ALERT_COUNT = 384`, the five signatures with the origin
highlighted, and the takeaway.

➡️ Next: **`04_mcp_servers.md`**.
