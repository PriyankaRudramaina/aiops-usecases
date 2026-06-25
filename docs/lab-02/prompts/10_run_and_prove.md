# Prompt 10 — Run end-to-end & prove it correlates

**Goal:** the payoff and the proof. Collapse one storm to one incident (real Teams card + real GitHub
issue); then inject **two** simultaneous, unrelated faults and show the agents produce **two**
incidents — proving they *correlate*, not blindly merge everything into one. This is what lets your
SREs trust the system to suppress noise without hiding real incidents.

---

### Run the full story (one storm → one incident)

```powershell
python generate_data.py --fault error_storm --fast-forward     # ~384 raw alerts; wait ~1-2 min
python serve_mcp.py                                            # leave running
```
Then in `correlation_lab.ipynb`: run **Step A** (see the storm) → **Steps 7–9** (correlators →
workflow → UI). Expected: **384 → 1** incident, origin `payments-sql-db`/`payment-service`, **one**
GitHub issue + **one** Teams card, "suppressed 383 alerts".

### Prove it correlates (two faults → two incidents)

```powershell
python generate_data.py --fault error_storm --second-fault inventory --fast-forward
```
Wait ~1-2 min, re-run the workflow + UI cells. Now the data holds **two independent** storms (payment
path + inventory path); the agents should produce **two** incidents with **two** origins — not one
merged blob. Same agents, no code change: that's correlation, not blind dedup.

### Prove the ensemble (disable a strategy)

In the workflow cell, drop the Textual correlator from the `asyncio.gather` and re-run on the
two-fault data; grouping usually degrades (e.g. the two incidents bleed together or an echo is missed).
Discuss: each strategy catches what the others miss — that's why we run three.

### Prove the memory (HITL split is respected)

If the agents ever over-merge, use the **Split** control to separate the groups; it lands in
`.groupings.json`. Re-inject the same storm and re-run — the Merge+Dedup agent now **respects the
split**. Open `.groupings.json` and show the room what the team learned.

### Talk track
*"Same information, one sentence instead of four hundred pages — and it tells you where it started.
Inject a second, unrelated fault and it doesn't paper over it; you get two incidents, not one. That's
a correlator you can trust to quiet the pager without hiding a real outage."*

### Tidy up

```powershell
python -c "import grouping_memory as gm; gm.forget_all()"   # reset memory between rehearsals
# close the test GitHub issues your run created if you don't want them lingering
```

> Demo tips: generate each case **once** and run within ~10 minutes (stacked backdated windows blur the
> storm). The Narrator emits real Teams cards + GitHub issues every run — use a throwaway channel/repo.
