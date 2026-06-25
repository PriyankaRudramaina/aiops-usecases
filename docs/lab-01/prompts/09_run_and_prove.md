# Prompt 09 — Run end-to-end & prove it reasons

**Goal:** the payoff and the proof. Run the whole thing once on the original incident, then change
where the fault is and show the agents reach a *different, correct* conclusion — proving they reason,
not memorize. This is what lets your SREs trust the pattern for their own incidents.

---

### Run the full story (original incident)

```powershell
python generate_data.py --fault bad_deploy --fast-forward     # once; wait ~1-2 min for ingestion
python serve_mcp.py                                           # leave running
```
Then in `rca_lab.ipynb`: run **Step A** (see the signal) → **Steps 6–8** (agents → workflow → UI).
Expected verdict: cause = **payments-sql-db / payment-service**, symptom = checkout-api,
inventory healthy, deploy **v2.4.1** correlated.

### Prove it reasons (move the fault)

```powershell
python generate_data.py --fault slow_dependency --slow-target inventory-sql-db --fast-forward
```
Wait ~1-2 min, then re-run the workflow + UI cells. The verdict should now blame **inventory** —
same agents, no code change. Optionally use Copilot to vary it further:

```
Re-run the RCA workflow against the new data and summarize, in one sentence each, how the Triage,
RCA, and Validator conclusions changed now that inventory-sql-db is the slow dependency.
```

### Talk track
*"Same three agents, nothing rewritten — we moved the fault and they followed the evidence. That's
the difference between an agent that reasons over your telemetry and a script that only knows one
answer. This is the pattern you can point at your own services."*

> Tidy demo tip: **generate data once per session and run within ~10 minutes.** Repeated generation
> stacks backdated windows and pollutes the baseline, blurring the 53 → 1500 contrast.
