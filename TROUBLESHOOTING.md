# Troubleshooting

Most "it's broken" moments in these labs are one of a handful of known gotchas — provisioning,
Azure RBAC, ingestion lag, or a stale MCP server. Work top-down through the relevant section.

---

## Provisioning (`pwsh provision/01_provision.ps1`)

### `gpt-4o` / `GlobalStandard` warns or fails for my region
The model SKU or version isn't offered where you're provisioning. Edit
`provision/parameters.psd1` — change `ModelSkuName`, `ModelVersion`, and/or `Location` — and re-run
`01_provision.ps1`. It's reuse-first, so re-running only fills the gaps.

### Re-running provisioning errors on a resource that already exists
It shouldn't — every step is **check-then-create** and logs `[reuse] <type> <name>`. If you see a
hard failure instead, you're likely on an older copy of the prompt-generated script. Re-generate
`provision/01_provision.ps1` from `prompts/00_provision_azure.md`, which specifies probe-with-`Get-*`
before `New-*` for every resource.

### "Required Az module not found"
Install the modules the lab needs:
```powershell
Install-Module Az.Accounts, Az.Resources, Az.OperationalInsights, Az.ApplicationInsights, Az.CognitiveServices -Scope CurrentUser
```
Then `Connect-AzAccount` (PowerShell) **and** `az login` (CLI) — prompt 00 uses both.

### lab-02 / lab-03: I already ran lab-01 — do I re-provision everything?
No. Prompt 00 is **reuse-first**: it keeps your resource group, App Insights, and Azure OpenAI and
only adds what's new (e.g. lab-02's **text-embedding** deployment).

---

## Authentication & RBAC

### The agents return **401 / Unauthorized** from Azure OpenAI
Auth is **AAD via `DefaultAzureCredential`**, not an API key. Assign yourself the data-plane role:
> **`Cognitive Services OpenAI User`** on the Azure OpenAI account.
RBAC propagation can take a minute. Confirm `az login` points at the right tenant/subscription
(`az account show`).

### "It's asking for an API key" / I see `OPENAI_API_KEY` somewhere
By design there is **no API key** in this project. Never set `OPENAI_API_KEY` — the agents force
Azure routing, and a stray key risks hitting public OpenAI. If a generated file references one,
regenerate it from the prompt; the `.env` should only contain `AZURE_OPENAI_*` + telemetry values.

### `DefaultAzureCredential` can't find a credential
Run `az login` in the same shell/session the notebook and `serve_mcp.py` run from. On Windows,
the Azure CLI credential is the simplest path.

---

## Telemetry & data generation

### Queries return nothing / the contrast is missing
**App Insights ingestion lag.** Allow **1–3 minutes** after `generate_data.py` before the telemetry
is queryable. Generate the data **once** per session and run the lab within ~10 minutes — stale or
stacked time windows blur the before/after the demo depends on.

### The "smoking gun" looks weak or the windows overlap
You probably generated data more than once, stacking fault windows. Wait for the current window to
age out, or re-generate fresh and run promptly. Use `--fast-forward` so the fault lands in the
recent, queryable window.

### `APPINSIGHTS_RESOURCE_ID` / classic table names don't resolve
`telemetry-mcp` queries the App Insights **resource scope** so classic table names (`requests`,
`dependencies`) resolve. Make sure `.env` has the full resource id:
`/subscriptions/<sub>/resourceGroups/<rg>/providers/microsoft.insights/components/<name>`.
`provision/02_write_dotenv.ps1` writes this; if it's blank, re-run it.

---

## MCP servers (`python serve_mcp.py`)

### A tool call hangs or "connection refused"
`serve_mcp.py` must be **running in its own terminal** while you run the notebook. The servers are
served over **Streamable HTTP** — confirm the process is up and the URLs in `config.py` match.

### I edited a server file and behavior didn't change
**Restart `serve_mcp.py`.** It doesn't hot-reload; stop it and start it again after any change to a
`*_server.py` file.

### `ModuleNotFoundError` for a server dependency
You're likely on a different interpreter than the one the notebook uses. Activate the same Python
3.12 environment for both the server terminal and the notebook kernel.

---

## lab-02 — Event correlation (real emits)

### No Teams card appears
`notify-mcp` POSTs an Adaptive Card to a **Power Automate "Workflows" webhook**. Re-create the flow:
*channel → Workflows → "Post to a channel when a webhook request is received"*, and put the URL in
`TEAMS_WEBHOOK_URL`. Older "Incoming Webhook" connector URLs may not accept the card payload.

### No GitHub issue is created
`create_ticket` opens an issue at `https://api.github.com/repos/<GITHUB_REPO>/issues`. You need a
**fine-grained PAT with Issues: read+write** on a repo you control. Set `GITHUB_REPO`
(`<handle>/<repo>`) and `GITHUB_TOKEN`. A 403 usually means the PAT lacks Issues write or isn't
scoped to that repo.

### It emitted to a real channel/repo during a rehearsal
`notify-mcp` emits **for real every run**. Use a **throwaway channel and repo** for practice and
**close stray issues** afterward.

### The embedding (textual) strategy errors
lab-02 needs a **text-embedding** deployment in addition to gpt-4o. Confirm
`AZURE_OPENAI_EMBED_DEPLOYMENT` in `.env` and that the deployment exists (prompt 00 adds it).

---

## lab-03 — Anomaly detection (local model)

### `train_local.py` fails or `local_model/` is empty
Train on **healthy** data first, then fit:
```powershell
python generate_data.py --fault healthy --hours 24 --fast-forward
python train_local.py
```
The Isolation Forest is fit on healthy-only telemetry; without it there's nothing to score against.

### Scoring 404s against an Azure ML endpoint
By default lab-03 scores **locally in-process** (`USE_LOCAL_SCORING = True`) — there is **no managed
endpoint**. If you see endpoint calls, you've flipped to the optional Azure ML path; set it back to
local unless you intend to stand up a workspace.

### scikit-learn / numpy import or version errors
Use **Python 3.12** and the environment the prompts install into. A mismatched numpy/scikit-learn
pairing is the usual culprit — recreate the venv and reinstall.

---

## Notebook

### A cell errors on first run
Each cell is *prompt → fill → run*. Make sure you ran the **foundation prompts** (config, data, MCP
servers) **before** the notebook, that `serve_mcp.py` is up, and that you're on the right kernel
(Python 3.12 with the lab's dependencies).

### Kernel can't see `.env` values
The notebook loads `.env` from the lab folder. Run the kernel with the lab directory as the working
directory, and confirm `provision/02_write_dotenv.ps1` actually wrote the file.

---

## Cleanup / cost

### Stop anything from billing
The model deployments bill by usage; lab-03 runs the model **locally** (no hourly compute). To
remove everything:
```powershell
pwsh provision/99_teardown.ps1            # removes the resource group (confirmation prompt)
pwsh provision/99_teardown.ps1 -PurgeOpenAI   # also purges the soft-deleted OpenAI account
```

---

Still stuck? Check the lab's `FACILITATOR.md` "Common pitfalls" section, then open an issue with the
lab number, the prompt/step you were on, and the exact error text.
