#requires -Version 7.0
<#
.SYNOPSIS
  Read-only prerequisite checks for the RCA lab provisioning. Makes no changes.
.DESCRIPTION
  Asserts: PowerShell 7+, the required Az modules are installed, an Az context is signed in,
  and (best-effort, via the az CLI) that the chosen model is offered in the target region.
#>
[CmdletBinding()]
param(
    [hashtable] $ParamOverrides = @{}
)

$ErrorActionPreference = 'Stop'
$ok = $true

function Write-Check([bool]$pass, [string]$msg) {
    if ($pass) { Write-Host "[ok]   $msg" -ForegroundColor Green }
    else       { Write-Host "[FAIL] $msg" -ForegroundColor Red; $script:ok = $false }
}

# --- Load parameters (defaults + overrides) ---
$paramsPath = Join-Path $PSScriptRoot 'parameters.psd1'
$p = Import-PowerShellDataFile -Path $paramsPath
foreach ($k in $ParamOverrides.Keys) { $p[$k] = $ParamOverrides[$k] }

Write-Host "=== RCA Lab — prerequisite check ===" -ForegroundColor Cyan

# 1. PowerShell version
Write-Check ($PSVersionTable.PSVersion.Major -ge 7) "PowerShell >= 7 (found $($PSVersionTable.PSVersion))"

# 2. Required Az modules
$required = @('Az.Accounts','Az.Resources','Az.OperationalInsights','Az.ApplicationInsights','Az.CognitiveServices')
foreach ($m in $required) {
    Write-Check ([bool](Get-Module -ListAvailable -Name $m)) "Az module present: $m"
}

# 3. Signed-in Az context
$ctx = $null
try { $ctx = Get-AzContext } catch {}
Write-Check ([bool]$ctx -and [bool]$ctx.Account) "Az context signed in$(if ($ctx) { " ($($ctx.Account.Id))" })"
if ($ctx) {
    Write-Host "       Subscription: $($ctx.Subscription.Name) [$($ctx.Subscription.Id)]" -ForegroundColor DarkGray
}

# 4. Best-effort: model offered in region (via az CLI; non-fatal if az missing)
$azCli = Get-Command az -ErrorAction SilentlyContinue
if ($azCli) {
    try {
        $models = az cognitiveservices model list --location $p.Location --query "[?model.name=='$($p.ModelName)'].model.version" -o tsv 2>$null
        if ($models) {
            Write-Check $true "Model '$($p.ModelName)' offered in '$($p.Location)' (versions: $($models -join ', '))"
            if ($models -notcontains $p.ModelVersion) {
                Write-Host "       NOTE: requested version '$($p.ModelVersion)' not in the list above — adjust parameters.psd1 if provisioning fails." -ForegroundColor Yellow
            }
        } else {
            Write-Host "[warn] Could not confirm '$($p.ModelName)' in '$($p.Location)' via az CLI (check region/quota)." -ForegroundColor Yellow
        }
    } catch {
        Write-Host "[warn] az CLI model probe failed (non-fatal): $($_.Exception.Message)" -ForegroundColor Yellow
    }
} else {
    Write-Host "[warn] az CLI not found — skipping the region model probe (non-fatal)." -ForegroundColor Yellow
}

Write-Host ""
if ($ok) { Write-Host "All required checks passed." -ForegroundColor Green; exit 0 }
else     { Write-Host "One or more required checks FAILED — fix them before provisioning." -ForegroundColor Red; exit 1 }
