# Prompt 03 — sample_signals.py

**Goal:** the curated, annotated fingerprint you show participants **first** — so they *feel why
static thresholds fail* before the model ever scores anything. The star of this lab is the reading
that is **high but expected** (a static rule false-alarms; the model + baseline agent stay quiet).

---

### Paste into GitHub Copilot Chat

```
Create sample_signals.py — a flat file holding the curated, annotated anomaly-detection signals and a
show() that prints them, plus as_html() for rich inline rendering in a notebook.

First, a STATIC-THRESHOLD tension pair (the motivation) — two readings a single rule "alert if p95 >
600 ms" gets WRONG:
- payment-service @ 02:00 (nightly batch): p95 600 ms — a static rule ALARMS, but this is NORMAL for
  this hour (false alarm at 2am).
- payment-service @ 12:00 (midday peak): p95 550 ms — a static rule stays SILENT, but 550 ms is
  already ABNORMAL for noon (baseline ~310 ms): a missed incident.
Land: the same number means different things at different times — you need "normal for this metric, at
this time, in combination", not one threshold.

Then SIGNALS (list of dicts: signal, normal, live, score, note) — the live window the agents score,
with the model's anomaly score 0..1 and what each means:
1. payments-sql-db (dependency, SQL): "p95 ~50 ms, score 0.05" / "p95 1400 ms, score 0.94" /
   note: CLEAR ANOMALY (spike) — multivariate score high; passes straight through, no human needed.
2. payment-service (requests): "p95 ~310 ms, score 0.06" / "p95 540 ms creeping, score 0.79" /
   note: GRADUAL LEAK — a slow upward creep a static threshold misses; the model catches the trend.
3. checkout-api (requests): "p95 ~300 ms, score 0.07" / "p95 720 ms, score 0.83" /
   note: downstream pain surfaces here too — flagged, but it is the symptom, not the cause.
4. inventory-service (requests): "p95 ~80 ms, score 0.04" / "p95 82 ms, score 0.05" /
   note: HEALTHY CONTROL — clear normal; dropped, never pages.
5. payment-service @ batch hour (requests): "p95 ~310 ms (midday)" / "p95 600 ms @ 02:00, raw 0.58 ->
   adjusted 0.20" / note: SEASONAL-NORMAL BURST — high but EXPECTED for this hour; the Baseline agent
   pulls the score down and SUPPRESSES it. This is the one a static rule would false-alarm on.
6. an AMBIGUOUS case (requests, e.g. payment-gateway path): "score 0.50" /
   note: the only reading that pages a human (Confirm / Dismiss) — everything clearly high or clearly
   low auto-resolves; the mid-band is where human judgement (and memory) lives.

Also a TAKEAWAY string: a learned, seasonal, multivariate baseline flags the spike and the creep,
SUPPRESSES the high-but-expected batch reading, and asks a human only about the genuinely ambiguous
one — which is exactly what the agent team will do on its own.

show() prints the tension pair + the annotated signals + the takeaway. as_html() returns HTML (normal
in green, anomalous in red, suppressed in grey, ambiguous in amber) + the takeaway, for IPython.display.
```

---

### Quick check
`python sample_signals.py` prints the static-threshold tension pair, the annotated signals with their
scores, and the takeaway.

➡️ Next: **`04_train_local.md`**.
