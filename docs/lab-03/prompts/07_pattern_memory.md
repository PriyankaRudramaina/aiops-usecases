# Prompt 07 — pattern_memory.py

**Goal:** a tiny memory so the team **learns from the operator**. When a human Confirms or Dismisses
an ambiguous anomaly, we remember it by a **fingerprint**; the next time the same pattern shows up,
the Triager resolves it the same way automatically — no page. (The doc calls for simple persistence
you can later swap for Cosmos DB; a local JSON file is perfect for the lab.)

**Before you run this:** `config.py` exists. (No new deps — just the standard library.)

---

### Paste into GitHub Copilot Chat

```
Create pattern_memory.py — a flat module backing a local JSON file (.patterns.json next to this file)
that remembers operator decisions about ambiguous anomalies. No classes needed.

- fingerprint(service, top_feature, score, hourofday) -> a stable string key that buckets similar
  anomalies together: f"{service}|{top_feature}|{score_band}|{hour_bucket}" where score_band is
  "low"/"mid"/"high" by thresholds (low <0.35, high >0.75, else mid) and hour_bucket groups the hour
  into "batch" (1..3) / "business" (8..20) / "offpeak" (else). (Coarse on purpose so a near-repeat
  matches.)
- recall(fp) -> the stored {decision, by, at, note} for that fingerprint, or None. decision is
  "confirmed" or "dismissed".
- remember(fp, decision, by="operator", note="") -> append/overwrite the record (with an ISO
  timestamp passed in by the caller, since we don't hard-code clocks) and persist atomically.
- auto_resolution(fp) -> convenience: if recall(fp) is "dismissed" return ("suppress", record); if
  "confirmed" return ("escalate", record); else return (None, None). The Triager uses this to skip the
  human round-trip when we've seen the pattern before.
- a small forget_all() to reset between demo runs, and load_all() for the UI to show what's remembered.

Keep the file format human-readable so you can open .patterns.json and show the room what the agent
learned.
```

---

### Quick check
```python
import pattern_memory as pm
fp = pm.fingerprint("payment-service", "p95", 0.55, 2)
pm.remember(fp, "dismissed", note="known nightly batch", at="2026-06-23T02:14:00")
print(pm.auto_resolution(fp))   # -> ('suppress', {...})
```

➡️ Next: open `anomaly_lab.ipynb` and build the agents — **`08_agents.md`**.
