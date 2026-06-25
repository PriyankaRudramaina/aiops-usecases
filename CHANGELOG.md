# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Because the labs are built
*from prompts* rather than shipped as code, "changes" here mean changes to **prompts, lab flow,
facilitator guides, and documentation**.

## [Unreleased]

### Added
- Top-level repository documentation: `README.md`, `CONTRIBUTING.md`, `TROUBLESHOOTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`, `LICENSE`, and `.gitignore`.

## [1.0.0] - 2026-06-25

### Added
- **lab-01 — Automated Root Cause Analysis.** A Triage → RCA → Validator agent team that walks the
  service topology, compares faulty vs. healthy windows, correlates a deployment, and produces an
  evidence-backed root cause behind a human approval gate. Built from prompts `00`–`09` plus
  `rca_lab.ipynb`; reasoning + retrieval only (no ML).
- **lab-02 — Event Correlation, Deduplication & Alert Grouping.** A correlation team that collapses
  a ~384-page alert storm into one narrated incident emitted once (real Teams card + real GitHub
  issue), running three concurrent strategies — temporal, topological, and textual (Azure OpenAI
  embeddings) — reconciled by a Merge+Dedup agent and a Narrator. Built from prompts `00`–`10` plus
  `correlation_lab.ipynb`. Includes split/merge grouping memory and a "two faults → two incidents"
  proof.
- **lab-03 — Anomaly Detection & Dynamic Baselining.** A detection team that learns a seasonal,
  multivariate baseline (Isolation Forest trained and scored **locally** with scikit-learn), scores
  live telemetry in-process, suppresses high-but-expected readings, and auto-resolves confirmed-
  benign repeats via pattern memory — with a human gate only for ambiguous cases. Built from
  prompts `00`–`11` plus `anomaly_lab.ipynb`.
- **Shared lab conventions.** Reuse-first PowerShell provisioning that writes `.env`; AAD-only auth
  via `DefaultAzureCredential` (no API keys); read-only MCP servers over Streamable HTTP; synthetic
  `generate_data.py` carrying each lab's fault "fingerprint"; per-lab `FACILITATOR.md` teaching
  scripts and `.env.example` templates.

[Unreleased]: https://example.com/aiops-usecases/compare/v1.0.0...HEAD
[1.0.0]: https://example.com/aiops-usecases/releases/tag/v1.0.0
