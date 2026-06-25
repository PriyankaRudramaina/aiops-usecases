# Agentic AIOps Use Cases

> Hands-on, instructor-led labs where you **build** a small team of AI agents that do real SRE
> work — root cause analysis, anomaly detection, and alert-storm correlation — over live Azure
> telemetry. **Nothing here is pre-written code.** Every Python file, ML model, agent, workflow,
> and UI is *composed* by running the prompts in each lab with **GitHub Copilot**.

The teaching point across all three labs is the **operational payoff**: a war room of dashboards
and human toil becomes an autonomous, evidence-backed, seconds-long investigation — with a human
still in the loop where it matters.

---

## The labs

Each lab lives in [`docs/`](docs/) and is **self-contained**: it re-builds its own foundation, so
you can run them in any order. If you've already done an earlier lab, prompt `00` is *reuse-first*
and keeps your existing resource group / App Insights / Azure OpenAI as-is.

| Lab | Topic | What you build | Key technique |
|-----|-------|----------------|---------------|
| [**lab-01**](docs/lab-01/) | **Automated Root Cause Analysis** | A Triage → RCA → Validator agent team that walks the service topology, correlates a deploy, and lands an evidence-backed root cause behind a human approval gate. | Reasoning + retrieval over telemetry (*no ML* — and why that's the right call) |
| [**lab-02**](docs/lab-02/) | **Event Correlation, Deduplication & Alert Grouping** | A correlation team that collapses a ~384-page alert **storm** into **one** narrated incident, emitted **once** (a real Teams card + a real GitHub issue) — without hiding a second, unrelated incident. | Three concurrent strategies (temporal, topological, textual embeddings) → Merge+Dedup → Narrator |
| [**lab-03**](docs/lab-03/) | **Anomaly Detection & Dynamic Baselining** | A detection team that learns a seasonal, multivariate baseline, scores live telemetry in-process, suppresses high-but-expected readings, and stops paging on confirmed-benign repeats. | **Isolation Forest** trained & scored **locally** with scikit-learn (no Azure ML) |

> ℹ️ The README *title* inside `docs/lab-02` and `docs/lab-03` predates a folder renumber — match
> each lab by the notebook it builds (`correlation_lab.ipynb` = correlation, `anomaly_lab.ipynb`
> = anomaly detection), not the in-file title.

## How a lab works

Every lab follows the same rhythm:

1. **Run the prompts in order** (Copilot Chat in VS Code). Each prompt in `prompts/` generates one
   piece — provisioning scripts, config, the data generator, the MCP servers.
2. **The foundation becomes files** in the lab folder; then the **agents → workflow → UI** are
   built **inside the notebook**, where each step is *prompt → fill the cell → run it*.
3. **You see it work** at every step — the agents reason, call MCP tools over Streamable HTTP, and
   land the verdict; the UI lights up the topology, the trace, and the before/after.

```
prompts/00_provision_azure.md   →  provision/*.ps1   →  .env
prompts/01..NN (config, data, MCP servers)           →  *.py
the notebook (agents → workflow → UI)                →  *_lab.ipynb
```

## Architecture (shared shape)

```mermaid
flowchart TB
  NB["Notebook / web console<br/>(topology graph, tool-call trace, before/after, verdict)"]
  NB --> WF["Agent workflow<br/>(fan-out specialists + human-in-the-loop gate)"]
  WF -->|reasoning| LLM["Azure OpenAI — gpt-4o (+ embeddings in lab-02)"]
  WF -->|tools over MCP / Streamable HTTP| MCP{{"MCP servers (mostly read-only)"}}
  MCP --> TEL["telemetry-mcp"]
  MCP --> TOP["topology-mcp"]
  MCP --> OTH["deployments / notify / azureml-mcp"]
  TEL -->|KQL, resource scope| AI[("Application Insights")]
  GEN["generate_data.py"] -->|synthetic telemetry| AI
```

## Prerequisites

- **PowerShell 7+** with the Az modules (`Az.Accounts`, `Az.Resources`, `Az.OperationalInsights`,
  `Az.ApplicationInsights`, `Az.CognitiveServices`)
- **Azure CLI** (`az login`) and an **Azure subscription with Azure OpenAI access**
  - a **gpt-4o** deployment (all labs)
  - a **text-embedding** deployment (lab-02 only)
- **Python 3.12**
- **VS Code** with **GitHub Copilot** (Chat) — this is how you build the labs
- Familiarity with **Microsoft Agent Framework** (agents, tools, MCP servers) — the labs are about
  *assembling* it to solve a real SRE problem, not learning it from scratch
- **lab-02 only:** a **Teams channel** (Power Automate "Workflows" webhook) and a **GitHub repo +
  fine-grained PAT** you manage — `notify-mcp` does **real** emits every run

Authentication to Azure is **AAD via `DefaultAzureCredential`** (`az login`) — **no API keys**.
After provisioning, assign yourself **`Cognitive Services OpenAI User`** on the OpenAI account for
data-plane access, or the agents will 401.

## Quick start

```powershell
# 1. Provision Azure (reuse-first; safe to re-run) — writes .env
cd docs/lab-01
pwsh provision/00_check_prereqs.ps1
pwsh provision/01_provision.ps1
pwsh provision/02_write_dotenv.ps1

# 2. Generate synthetic telemetry once, then wait ~1-2 min for ingestion
python generate_data.py --fault bad_deploy --fast-forward

# 3. Start the MCP servers (leave running in their own terminal)
python serve_mcp.py

# 4. Open the notebook and run it top to bottom
#    docs/lab-01/rca_lab.ipynb
```

The exact `generate_data.py` faults and run commands differ per lab — see each lab's `README.md`.

## Cost & cleanup

- The model deployments bill by usage; **lab-03 trains and scores locally** (scikit-learn), so there
  is no Azure ML workspace, managed endpoint, or hourly compute charge.
- **lab-02 emits for real** (Teams card + GitHub issue) on every run — use a **throwaway channel and
  repo** for rehearsals and close stray issues afterward.
- When you're completely done, tear the Azure resources down:
  ```powershell
  pwsh provision/99_teardown.ps1   # Remove-AzResourceGroup, with a confirmation prompt
  ```

## Repository layout

```
aiops-usecases/
├── docs/
│   ├── lab-01/   # Automated Root Cause Analysis
│   ├── lab-02/   # Event Correlation, Deduplication & Alert Grouping
│   └── lab-03/   # Anomaly Detection & Dynamic Baselining
│       ├── prompts/        # the build sequence (run these with Copilot)
│       ├── *.env.example   # template for the provisioning-written .env
│       ├── README.md       # what you build + run instructions
│       ├── FACILITATOR.md  # the teaching script: story, demo beats, what to say
│       └── *_lab.ipynb      # where the agents → workflow → UI come to life
├── CONTRIBUTING.md
├── TROUBLESHOOTING.md
├── SECURITY.md
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
└── LICENSE
```

## For facilitators

Each lab ships a **`FACILITATOR.md`** — the instructor's teaching script: the business story, the
run-of-show demo beats, pause points, anticipated Q&A, and rehearsed-in-advance pitfalls. Read it
before you run a session, and **practice the build once beforehand** so it runs smoothly in front
of participants.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Because these labs are built *from prompts*, the most
valuable contributions are clearer prompts, better facilitator notes, and fixes to the lab flow —
see the guide for how the prompt-driven structure shapes a good change.

## License

[MIT](LICENSE) © 2026 Ramkumar
