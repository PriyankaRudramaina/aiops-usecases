# Prompt 00 — Provision Azure (PowerShell)

**Goal:** generate the PowerShell scripts that create the Azure resources this lab needs, then run
them. This lab trains the model **locally** (prompt 04), so it needs only **telemetry** (Log Analytics
+ Application Insights) and the **LLM** (Azure OpenAI) — **no Azure ML workspace, no managed endpoint,
no compute quota**. The script is **reuse-first**: if a resource already exists it is reused as-is, and
only the missing pieces are created — so re-running it, **or running it after you already did lab-01**
(you keep the same RG + App Insights + Azure OpenAI), is always safe.

**Before you run this:** PowerShell 7+, the Az modules
(`Az.Accounts, Az.Resources, Az.OperationalInsights, Az.ApplicationInsights, Az.CognitiveServices`),
Azure CLI, and `Connect-AzAccount` + `az login` done.

---

### Paste into GitHub Copilot Chat

```
Generate PowerShell Core (pwsh 7) scripts in a provision/ subfolder that REUSE-FIRST provision the
Azure resources for an agentic AIOps anomaly-detection lab, plus a parameters file. Use the Az
PowerShell modules. Create:

- provision/parameters.psd1 — defaults: Location='eastus2', ResourceGroup='rg-aiops-labs',
  LogAnalyticsName, AppInsightsName, OpenAIAccountName (globally unique), OpenAISku='S0',
  ModelName='gpt-4o', ModelVersion='2024-11-20', ModelDeploymentName='gpt-4o', ModelCapacity=20,
  ModelSkuName='GlobalStandard', ApiVersion='2024-10-21'.
  Load with Import-PowerShellDataFile; allow a -ParamOverrides hashtable.

- provision/00_check_prereqs.ps1 — read-only: assert pwsh>=7, the required Az modules, Get-AzContext is
  signed in, and (best-effort via az CLI) that gpt-4o is offered in the region.

- provision/01_provision.ps1 — REUSE-FIRST, check-then-create for EVERY resource: probe with the
  Get-* cmdlet first; if it exists, reuse it and log `[reuse] <type> <name>`; only if it is missing,
  create it and log `[create] <type> <name>`. Never error out or recreate when something is already
  there — partially-provisioned subscriptions and re-runs (incl. a participant who already did lab-01)
  must both succeed and just fill the gaps. Apply this to each step:
  Get-AzResourceGroup / New-AzResourceGroup;
  Get-AzOperationalInsightsWorkspace / New-AzOperationalInsightsWorkspace;
  Get-AzApplicationInsights / New-AzApplicationInsights -WorkspaceResourceId <law id> (workspace-based);
  Get-AzCognitiveServicesAccount / New-AzCognitiveServicesAccount -Kind OpenAI -CustomSubdomainName
  (handle a SOFT-DELETED account of the same name: on a name conflict, purge the soft-deleted account
  with Remove-AzCognitiveServicesAccount -InRemovedState -Force, then recreate);
  Get-AzCognitiveServicesAccountDeployment / New-AzCognitiveServicesAccountDeployment for gpt-4o
  (reuse the deployment if its name already exists, even if model version differs — just log it).
  Then ALWAYS write the outputs JSON (assembled from whatever now exists, reused or freshly created):
  App Insights connection string, App Insights RESOURCE id, Log Analytics customer id, Azure OpenAI
  endpoint, deployment name, api version, subscription id, resource group, location.

- provision/02_write_dotenv.ps1 — read the outputs JSON and write a repo-root .env with:
  APPINSIGHTS_CONNECTION_STRING, APPINSIGHTS_RESOURCE_ID, LOGANALYTICS_WORKSPACE_ID,
  AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT, AZURE_OPENAI_API_VERSION, AZURE_SUBSCRIPTION_ID,
  AZURE_RESOURCE_GROUP, AZURE_LOCATION. IMPORTANT: never write OPENAI_API_KEY (auth is AAD via
  DefaultAzureCredential). Write UTF-8 without BOM.

- provision/99_teardown.ps1 — Remove-AzResourceGroup with a confirmation prompt; optional
  -PurgeOpenAI to purge the soft-deleted OpenAI account.
```

---

### Then run

```powershell
pwsh provision/00_check_prereqs.ps1
pwsh provision/01_provision.ps1        # reuses lab-01 resources if present
pwsh provision/02_write_dotenv.ps1     # writes .env
```

If gpt-4o / `GlobalStandard` warns for your region, change `ModelSkuName`/`ModelVersion`/`Location`
in `parameters.psd1` and re-run `01_provision.ps1`. After provisioning, assign yourself the
**`Cognitive Services OpenAI User`** role on the OpenAI account so the gpt-4o agents work under
`DefaultAzureCredential`. (No Azure ML role is needed — training and scoring are local.)

> Cost note: this lab provisions **no billing compute** — App Insights + Azure OpenAI are pay-per-use,
> and the Isolation Forest runs locally. Run `99_teardown.ps1` when you're completely done.

➡️ Next: **`01_config_and_topology.md`**.
