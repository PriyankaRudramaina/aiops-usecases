# Prompt 11 — Run end-to-end, prove the baseline & the memory

**Goal:** the payoff and two proofs. Run the whole thing on the live spike; then show the two things a
static threshold can't do — **suppress a high-but-expected reading** (the baseline agent earns its
keep) and **auto-resolve a repeat** (the memory earns its keep). This is what lets your SREs trust the
detector to page them less, not more.

---

### Run the full story (the live spike)

```powershell
# one-time setup: build the healthy baseline, then train the local model on it
python generate_data.py --fault healthy --hours 24 --fast-forward   # tagged sample.kind="healthy"
python train_local.py                                               # fits local_model/ on healthy data

python generate_data.py --fault slow_dependency --fast-forward      # the live anomaly; wait ~1-2 min
python serve_mcp.py                                                 # leave running
```
Then in `anomaly_lab.ipynb`: run **Step A** (see the signal) → **Steps 9–11** (agents → workflow → UI).
Expected: `payment-service` (driven by `dep_p95`) and `checkout-api` flagged **high/red**;
`inventory-service` dropped. (Sanity check: the real spike must be **red, not grey** — if it's
suppressed, your seasonal baseline is polluted; regenerate the healthy window and `train_local.py`.)

### Prove the trend (catch the slow creep a threshold misses)

```powershell
python generate_data.py --fault gradual_leak --leak-target payment-service --fast-forward
```
Wait ~1-2 min, re-run the workflow + UI cells. `payment-service` p95 never *breaches* a single line —
it just creeps (~320 → 540 ms) — so a static threshold stays silent, but the model flags it on the
multivariate pattern (rising p95 + dep_p95, off its seasonal baseline). This is the "missed midday
incident" from §1, now caught.

### Prove the baseline (suppress high-but-expected)

```powershell
python generate_data.py --fault seasonal_normal --at-hour 2 --fast-forward
```
Wait ~1-2 min, re-run the workflow + UI cells. The batch-hour `payment-service` reading is high in raw
p95 but the Baseline agent marks it **expected for 02:00** — it shows up **suppressed (grey) or low,
not red**. Re-run with `--at-hour 12` and the *same* p95 looks abnormal for noon: same number,
different verdict, because the baseline is seasonal.

### Prove the memory (auto-resolve a repeat)

Run the workflow so an **ambiguous** case reaches the gate; click **Dismiss** (e.g. "known batch
blip"). Re-inject the same pattern and re-run:

```powershell
python generate_data.py --fault seasonal_normal --at-hour 2 --fast-forward
```
This time the Triager checks `.patterns.json`, finds the dismissal, and **auto-resolves it — no page**.
Open `.patterns.json` and show the room what the team learned.

### Talk track
*"Same detector, nothing rewritten. It flags the real spike and the slow creep, it stays quiet on the
2 a.m. batch window a static rule would page you for, and once you tell it 'that one's fine' it stops
asking. That's a detector that earns trust — fewer false pages, no missed creeps."*

### Tidy up

```powershell
python -c "import pattern_memory as pm; pm.forget_all()"   # reset the memory between rehearsals
```

> No billing compute to tear down — the model is local. When you're completely done with the lab,
> `pwsh provision/99_teardown.ps1` removes the App Insights + Azure OpenAI resources.
> Demo tips: generate data **once per case** and run within ~10 minutes (stacked backdated windows
> blur the contrast).
