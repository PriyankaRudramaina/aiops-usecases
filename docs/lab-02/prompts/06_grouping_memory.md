# Prompt 06 — grouping_memory.py

**Goal:** a tiny memory so the team **learns the operator's groupings**. When a human **splits** a
wrongly-merged incident (or **merges** two the agents kept apart), we remember that correction by a
fingerprint of the services involved; on the next storm the Merge+Dedup agent **respects** it instead
of repeating the mistake. (Simple local JSON — swap for Cosmos DB later.)

**Before you run this:** `config.py` exists. (No new deps — standard library only.)

---

### Paste into GitHub Copilot Chat

```
Create grouping_memory.py — a flat module backing a local JSON file (.groupings.json next to this file)
that remembers operator split/merge corrections about incidents. No classes needed.

- fingerprint(services) -> a stable key from a set of service names: sorted, lowercased, joined with
  "|" (so {checkout-api, payment-service} and {payment-service, checkout-api} map to the same key).
- remember_split(services_group_a, services_group_b, by="operator", at=...) -> record that these two
  service sets must be KEPT APART (store both fingerprints under a "split" relation with timestamp/by).
- remember_merge(services_a, services_b, by="operator", at=...) -> record that these must be JOINED
  (store under a "merge" relation).
- recall(services_a, services_b) -> "split" | "merge" | None : what the operator decided about whether
  these two candidate groups belong together. The Merge+Dedup agent calls this before combining two
  groups: "split" forces them apart, "merge" forces them together, None = use its own judgement.
- a small forget_all() to reset between demo runs, and load_all() for the UI to show what's remembered.

Persist atomically; keep the JSON human-readable so you can open .groupings.json and show the room what
the agent learned.
```

---

### Quick check
```python
import grouping_memory as gm
gm.remember_split(["payment-service","checkout-api"], ["inventory-service"], at="2026-06-23T20:14:00")
print(gm.recall(["payment-service"], ["inventory-service"]))   # -> "split"
```

➡️ Next: open `correlation_lab.ipynb` and build the correlators — **`07_agents.md`**.
