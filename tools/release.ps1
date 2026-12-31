<#
.SYNOPSIS
    End-to-end local release verification and package builder for Jeveration Studio.
#>
[CmdletBinding()]
param(
    [switch]$SkipTests,
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Version = (Get-Content (Join-Path $Root "VERSION") -Raw).Trim()
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

Write-Host "=== Jeveration Studio Release Builder v$Version ===" -ForegroundColor Cyan

if (-not $SkipTests) {
    & $Py -m pytest tests -v
    if ($LASTEXITCODE -ne 0) { throw "pytest failed" }
    & $Py tools/check_site.py
    if ($LASTEXITCODE -ne 0) { throw "check_site.py failed" }
}

if (Test-Path (Join-Path $Root "dist\SHA256SUMS.txt")) { Remove-Item (Join-Path $Root "dist\SHA256SUMS.txt") -Force }
& (Join-Path $PSScriptRoot "build_exe.ps1")
& (Join-Path $PSScriptRoot "build_portable.ps1")

if (-not $SkipInstaller) {
    try {
        & (Join-Path $PSScriptRoot "build_installer.ps1")
    } catch {
        Write-Warning "Skipping Inno Setup installer locally: $($_.Exception.Message)"
    }
}

Write-Host "`nArtifacts in dist/:" -ForegroundColor Green
Get-ChildItem (Join-Path $Root "dist") -File | Format-Table Name, @{N="MB";E={[math]::Round($_.Length/1MB,2)}} -AutoSize
