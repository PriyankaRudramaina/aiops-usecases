# Prompt 00 — Provision Azure (PowerShell) + the two manual setups

**Goal:** generate the PowerShell scripts that create the Azure resources this lab needs, then run
them. Correlation needs **no Azure ML** — only telemetry + the LLM + a **text-embedding** deployment
(for the textual-similarity correlator). The script is **reuse-first**: existing resources are reused
as-is and only the missing pieces are created — so re-running it, **or running it after lab-01/02**
(you keep the same RG + App Insights + Azure OpenAI and only the embeddings deployment is added), is
always safe.

Two things a script **cannot** create — you do these by hand once (see the bottom of this file):
a **Teams Workflows webhook** and a **GitHub PAT + sample repo**.

**Before you run this:** PowerShell 7+, the Az modules
(`Az.Accounts, Az.Resources, Az.OperationalInsights, Az.ApplicationInsights, Az.CognitiveServices`),
Azure CLI, and `Connect-AzAccount` + `az login` done.

---

### Paste into GitHub Copilot Chat

```
Generate PowerShell Core (pwsh 7) scripts in a provision/ subfolder that REUSE-FIRST provision the
Azure resources for an agentic AIOps correlation lab, plus a parameters file. Use the Az PowerShell
modules. Create:

- provision/parameters.psd1 — defaults: Location='eastus2', ResourceGroup='rg-aiops-labs',
  LogAnalyticsName, AppInsightsName, OpenAIAccountName (globally unique), OpenAISku='S0',
  ModelName='gpt-4o', ModelVersion='2024-11-20', ModelDeploymentName='gpt-4o', ModelCapacity=20,
  ModelSkuName='GlobalStandard', ApiVersion='2024-10-21',
  EmbedModelName='text-embedding-3-small', EmbedModelVersion='1', EmbedDeploymentName='text-embedding-3-small',
  EmbedCapacity=50, EmbedSkuName='Standard'. Load with Import-PowerShellDataFile; allow a
  -ParamOverrides hashtable.

- provision/00_check_prereqs.ps1 — read-only: assert pwsh>=7, the required Az modules, Get-AzContext
  is signed in, and (best-effort via az CLI) that gpt-4o and text-embedding-3-small are offered in the
  region.

- provision/01_provision.ps1 — REUSE-FIRST, check-then-create for EVERY resource: probe with the
  Get-* cmdlet first; if it exists, reuse it and log `[reuse] <type> <name>`; only if it is missing,
  create it and log `[create] <type> <name>`. Never error out or recreate when something is already
  there — partially-provisioned subscriptions and re-runs (incl. a participant who already did lab-01/02)
  must both succeed and just fill the gaps. Apply this to each step:
  Get-AzResourceGroup / New-AzResourceGroup;
  Get-AzOperationalInsightsWorkspace / New-AzOperationalInsightsWorkspace;
  Get-AzApplicationInsights / New-AzApplicationInsights -WorkspaceResourceId <law id> (workspace-based);
  Get-AzCognitiveServicesAccount / New-AzCognitiveServicesAccount -Kind OpenAI -CustomSubdomainName;
  Get-AzCognitiveServicesAccountDeployment / New-AzCognitiveServicesAccountDeployment for BOTH gpt-4o
  AND the text-embedding deployment (reuse a deployment if its name already exists — just log it).
  Then ALWAYS write the outputs JSON (assembled from whatever now exists): App Insights connection
  string, App Insights RESOURCE id, Log Analytics customer id, Azure OpenAI endpoint, the gpt-4o
  deployment name, the embedding deployment name, the api version, subscription id, resource group,
  location.

- provision/02_write_dotenv.ps1 — read the outputs JSON and write a repo-root .env with:
  APPINSIGHTS_CONNECTION_STRING, APPINSIGHTS_RESOURCE_ID, LOGANALYTICS_WORKSPACE_ID,
  AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT, AZURE_OPENAI_EMBED_DEPLOYMENT, AZURE_OPENAI_API_VERSION,
  AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP, AZURE_LOCATION. Also append (with EMPTY values, as
  placeholders for the manual step) TEAMS_WEBHOOK_URL=, GITHUB_TOKEN=, GITHUB_REPO=. IMPORTANT: never
  write OPENAI_API_KEY (auth is AAD via DefaultAzureCredential). Write UTF-8 without BOM.

- provision/99_teardown.ps1 — Remove-AzResourceGroup with a confirmation prompt; optional
  -PurgeOpenAI to purge the soft-deleted OpenAI account.
```

---

### Then run

```powershell
pwsh provision/00_check_prereqs.ps1
pwsh provision/01_provision.ps1        # reuses lab-01/02 resources if present; adds the embeddings deployment
pwsh provision/02_write_dotenv.ps1     # writes .env (with empty TEAMS_WEBHOOK_URL / GITHUB_* placeholders)
```

After provisioning, assign yourself **`Cognitive Services OpenAI User`** on the OpenAI account (AAD
data-plane — needed for both chat and embeddings).

### The two manual setups (do once, then fill `.env`)

**1. Teams (Power Automate Workflows webhook)** — the modern replacement for the retired O365
Incoming-Webhook connector:
- In the target Teams channel → **⋯ → Workflows → "Post to a channel when a webhook request is
  received"** → finish. It generates an **HTTPS POST URL**.
- Put it in `.env` as `TEAMS_WEBHOOK_URL=<that url>`. (`draft_teams` will POST an Adaptive Card to it.)

**2. GitHub Issues** — for the consolidated ticket:
- Create (or pick) a **sample repo** you manage, e.g. `your-handle/aiops-incidents`.
- Create a **fine-grained PAT** with **Issues: Read and write** on that repo.
- Put both in `.env`: `GITHUB_REPO=your-handle/aiops-incidents` and `GITHUB_TOKEN=<pat>`.

➡️ Next: **`01_config_and_topology.md`**.
