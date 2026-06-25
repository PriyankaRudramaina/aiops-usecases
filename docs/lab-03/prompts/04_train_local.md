# Prompt 04 — featurize & train the Isolation Forest (locally)

**Goal:** turn the healthy telemetry into a feature table and train an **Isolation Forest** **locally**
with scikit-learn — the "learned, seasonal, multivariate baseline" the agents score against. We keep
the model **in the repo** (`local_model/`) and score it **in-process** in prompt 05, so there's **no
Azure ML workspace, no managed endpoint, no compute quota, and no hourly billing**. The model is tiny;
remote compute would be pure overhead.

**Before you run this:** the healthy training window is in App Insights
(`python generate_data.py --fault healthy --hours 24 --fast-forward`, tagged `sample.kind="healthy"`),
and `az login` is done (so the `azure-monitor-query` client can read App Insights). Install the deps:
`uv add azure-monitor-query scikit-learn mlflow pandas joblib`. (Isolation Forest is a custom estimator
— NOT AutoML, and NOT the retired Azure AI Anomaly Detector.)

---

### Paste into GitHub Copilot Chat

```
Create two flat, self-contained files that featurize the HEALTHY telemetry and train an Isolation
Forest locally. Use config.py (appinsights_resource_id, get_credential) and topology.FEATURES for the
column order.

1. featurize.py — export_training_features(out_csv): using azure-monitor-query LogsQueryClient on the
   App Insights RESOURCE scope (config.appinsights_resource_id(), config.get_credential()), build the
   per-(service, minute) feature table over the healthy window. For each service and 1-minute bin
   compute: p50, p95 (from requests duration), errRate, reqRate, and dep_p95 (the service's slowest
   leaf dependency p95 from dependencies). Recover hourofday/dayofweek from the stamped custom
   dimensions (customDimensions["sample.hourofday"] / ["sample.dayofweek"]), falling back to the bin
   timestamp. CRITICAL: filter BOTH the requests and dependencies queries to
   `where tostring(customDimensions["sample.kind"]) == "healthy"` so live fault windows never leak into
   the training baseline. Also scope to topology.SERVICES / DEPENDENCY_TARGETS. Write a pandas
   DataFrame with columns topology.FEATURES (+ service, timestamp for reference) to out_csv. Print row
   count and a head().

2. train_local.py — the driver (run from the lab folder):
   - call featurize.export_training_features("training_features.csv").
   - X = df[topology.FEATURES]; fit sklearn.ensemble.IsolationForest(n_estimators=200,
     contamination=0.02, random_state=42).
   - compute and persist, alongside the model, the artefacts the scorer needs:
       * feature_order.json  — {"features": topology.FEATURES}
       * feature_stats.json  — per-feature {mean, std} (std falls back to 1.0 when a column is constant)
         so the scorer can explain WHICH features drove a flag.
       * decision_stats.json — {mean, std} of model.decision_function(X) over the (all-normal) training
         set, so the scorer can calibrate a 0..1 anomaly score with good SPREAD instead of everything
         clustering at 0.5.
   - save the model with mlflow.sklearn.save_model(model, "local_model") and write the three json files
     INTO local_model/ (next to the MLmodel), so the scorer finds them. Print the saved path + the
     decision_stats.

Keep each file flat and self-contained; this is meant to be read by an SRE, not just run.
```

---

### Quick check

`python -c "import featurize; featurize.export_training_features('training_features.csv')"` writes a
CSV with the `topology.FEATURES` columns (healthy rows only). Then `python train_local.py` fits the
model, prints `decision_stats={...}`, and writes `local_model/` (containing `MLmodel`, the pickled
model, and `feature_order.json` / `feature_stats.json` / `decision_stats.json`).

> If you regenerate the healthy window, **re-run `train_local.py`** so the model learns the new
> baseline.

➡️ Next: **`05_mcp_servers.md`** wraps this local model as a `score` tool the agents can call.
