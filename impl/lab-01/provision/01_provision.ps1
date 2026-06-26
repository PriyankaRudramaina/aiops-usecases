#requires -Version 7.0
<#
.SYNOPSIS
  Idempotent, reuse-first provisioning of the Azure resources the RCA lab needs.
.DESCRIPTION
  For EVERY resource: probe with Get-* first. If it exists, reuse it ([reuse]); only if missing,
  create it ([create]). Never errors out or recreates when something is already there — re-runs and
  partially-provisioned subscriptions both succeed and just fill the gaps.

  Creates: resource group, Log Analytics workspace, workspace-based Application Insights,
  Azure OpenAI (Cognitive Services) account, and a gpt-5.1 model deployment.
  Always writes provision/outputs.json at the end (assembled from whatever now exists).
.NOTES
  RCA needs NO Azure ML — only telemetry (App Insights) + the LLM (Azure OpenAI).
#>
[CmdletBinding()]
param(
    [hashtable] $ParamOverrides = @{}
)

$ErrorActionPreference = 'Stop'

function Log-Reuse([string]$type, [string]$name)  { Write-Host "[reuse]  $type $name" -ForegroundColor DarkGray }
function Log-Create([string]$type, [string]$name) { Write-Host "[create] $type $name" -ForegroundColor Green }

# --- Load parameters ---
$paramsPath = Join-Path $PSScriptRoot 'parameters.psd1'
$p = Import-PowerShellDataFile -Path $paramsPath
foreach ($k in $ParamOverrides.Keys) { $p[$k] = $ParamOverrides[$k] }

$ctx = Get-AzContext
if (-not $ctx) { throw "Not signed in. Run Connect-AzAccount first." }
$subId = $ctx.Subscription.Id
Write-Host "=== Provisioning RCA lab into subscription $subId ===" -ForegroundColor Cyan

# --- 1. Resource group ---
$rg = Get-AzResourceGroup -Name $p.ResourceGroup -ErrorAction SilentlyContinue
if ($rg) { Log-Reuse 'ResourceGroup' $p.ResourceGroup }
else {
    $rg = New-AzResourceGroup -Name $p.ResourceGroup -Location $p.Location
    Log-Create 'ResourceGroup' $p.ResourceGroup
}

# --- 2. Log Analytics workspace ---
$law = Get-AzOperationalInsightsWorkspace -ResourceGroupName $p.ResourceGroup -Name $p.LogAnalyticsName -ErrorAction SilentlyContinue
if ($law) { Log-Reuse 'LogAnalytics' $p.LogAnalyticsName }
else {
    $law = New-AzOperationalInsightsWorkspace -ResourceGroupName $p.ResourceGroup -Name $p.LogAnalyticsName `
        -Location $p.Location -Sku 'PerGB2018'
    Log-Create 'LogAnalytics' $p.LogAnalyticsName
}

# --- 3. Application Insights (workspace-based) ---
$appi = Get-AzApplicationInsights -ResourceGroupName $p.ResourceGroup -Name $p.AppInsightsName -ErrorAction SilentlyContinue
if ($appi) { Log-Reuse 'AppInsights' $p.AppInsightsName }
else {
    $appi = New-AzApplicationInsights -ResourceGroupName $p.ResourceGroup -Name $p.AppInsightsName `
        -Location $p.Location -WorkspaceResourceId $law.ResourceId -Kind 'web'
    Log-Create 'AppInsights' $p.AppInsightsName
}
# Re-fetch to ensure connection string + ids are populated
$appi = Get-AzApplicationInsights -ResourceGroupName $p.ResourceGroup -Name $p.AppInsightsName

# --- 4. Azure OpenAI (Cognitive Services) account ---
$oai = Get-AzCognitiveServicesAccount -ResourceGroupName $p.ResourceGroup -Name $p.OpenAIAccountName -ErrorAction SilentlyContinue
if ($oai) { Log-Reuse 'OpenAIAccount' $p.OpenAIAccountName }
else {
    $oai = New-AzCognitiveServicesAccount -ResourceGroupName $p.ResourceGroup -Name $p.OpenAIAccountName `
        -Location $p.Location -Kind 'OpenAI' -SkuName $p.OpenAISku `
        -CustomSubdomainName $p.OpenAIAccountName -Force
    Log-Create 'OpenAIAccount' $p.OpenAIAccountName
}

# --- 5. Model deployment (gpt-5.1) ---
$dep = Get-AzCognitiveServicesAccountDeployment -ResourceGroupName $p.ResourceGroup `
        -AccountName $p.OpenAIAccountName -Name $p.ModelDeploymentName -ErrorAction SilentlyContinue
if ($dep) {
    Log-Reuse 'ModelDeployment' "$($p.ModelDeploymentName) (existing model $($dep.Properties.Model.Name) v$($dep.Properties.Model.Version))"
}
else {
    $dep = New-AzCognitiveServicesAccountDeployment -ResourceGroupName $p.ResourceGroup `
        -AccountName $p.OpenAIAccountName -Name $p.ModelDeploymentName `
        -Properties (New-Object -TypeName 'Microsoft.Azure.Management.CognitiveServices.Models.DeploymentProperties' -Property @{
            Model = New-Object -TypeName 'Microsoft.Azure.Management.CognitiveServices.Models.DeploymentModel' -Property @{
                Format  = 'OpenAI'
                Name    = $p.ModelName
                Version = $p.ModelVersion
            }
        }) `
        -Sku (New-Object -TypeName 'Microsoft.Azure.Management.CognitiveServices.Models.Sku' -Property @{
            Name     = $p.ModelSkuName
            Capacity = $p.ModelCapacity
        })
    Log-Create 'ModelDeployment' "$($p.ModelDeploymentName) ($($p.ModelName) v$($p.ModelVersion))"
}

# --- 6. Assemble + write outputs JSON (always) ---
$endpoint = $oai.Endpoint
if (-not $endpoint) { $endpoint = "https://$($p.OpenAIAccountName).openai.azure.com/" }

$outputs = [ordered]@{
    AppInsightsConnectionString = $appi.ConnectionString
    AppInsightsResourceId       = $appi.Id
    LogAnalyticsWorkspaceId     = $law.CustomerId.ToString()
    AzureOpenAIEndpoint         = $endpoint
    AzureOpenAIDeployment       = $p.ModelDeploymentName
    AzureOpenAIApiVersion       = $p.ApiVersion
    SubscriptionId              = $subId
    ResourceGroup               = $p.ResourceGroup
    Location                    = $p.Location
}

$outPath = Join-Path $PSScriptRoot 'outputs.json'
$outputs | ConvertTo-Json -Depth 5 | Set-Content -Path $outPath -Encoding utf8
Write-Host ""
Write-Host "Wrote outputs -> $outPath" -ForegroundColor Cyan
Write-Host "Next: pwsh provision/02_write_dotenv.ps1   (writes .env)" -ForegroundColor Cyan
Write-Host ""
Write-Host "REMINDER: assign yourself 'Cognitive Services OpenAI User' on the OpenAI account," -ForegroundColor Yellow
Write-Host "          or the agents will 401 on the AAD data-plane." -ForegroundColor Yellow
