#requires -Version 7.0
<#
.SYNOPSIS
  Tear down the RCA lab resource group. Prompts for confirmation.
.PARAMETER PurgeOpenAI
  Also purge the soft-deleted Azure OpenAI account (so its globally-unique name frees up immediately).
#>
[CmdletBinding()]
param(
    [hashtable] $ParamOverrides = @{},
    [switch]    $PurgeOpenAI
)

$ErrorActionPreference = 'Stop'

$paramsPath = Join-Path $PSScriptRoot 'parameters.psd1'
$p = Import-PowerShellDataFile -Path $paramsPath
foreach ($k in $ParamOverrides.Keys) { $p[$k] = $ParamOverrides[$k] }

$rg = Get-AzResourceGroup -Name $p.ResourceGroup -ErrorAction SilentlyContinue
if (-not $rg) {
    Write-Host "Resource group '$($p.ResourceGroup)' not found — nothing to remove." -ForegroundColor Yellow
    return
}

Write-Host "About to DELETE resource group '$($p.ResourceGroup)' and ALL its resources." -ForegroundColor Red
$answer = Read-Host "Type the resource group name to confirm"
if ($answer -ne $p.ResourceGroup) {
    Write-Host "Confirmation did not match — aborted." -ForegroundColor Yellow
    return
}

Remove-AzResourceGroup -Name $p.ResourceGroup -Force
Write-Host "[deleted] ResourceGroup $($p.ResourceGroup)" -ForegroundColor Green

if ($PurgeOpenAI) {
    try {
        Write-Host "Purging soft-deleted OpenAI account '$($p.OpenAIAccountName)'..." -ForegroundColor Cyan
        Remove-AzCognitiveServicesAccount -ResourceGroupName $p.ResourceGroup -Name $p.OpenAIAccountName `
            -Location $p.Location -InRemovedState -Force -ErrorAction Stop
        Write-Host "[purged] OpenAIAccount $($p.OpenAIAccountName)" -ForegroundColor Green
    } catch {
        Write-Host "[warn] Purge failed or not needed: $($_.Exception.Message)" -ForegroundColor Yellow
    }
}
