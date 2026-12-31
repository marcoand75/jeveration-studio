<#
.SYNOPSIS
    Compile Windows Inno Setup installer (`dist/Jeveration-Studio-<VERSION>-win64-setup.exe`).
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Version = (Get-Content (Join-Path $Root "VERSION") -Raw).Trim()
$ExePath = Join-Path $Root "dist\JeverationStudio\JeverationStudio.exe"
if (-not (Test-Path $ExePath)) {
    throw "Build dist\JeverationStudio\JeverationStudio.exe first via .\tools\build_exe.ps1"
}

$Iscc = (Get-Command iscc -ErrorAction SilentlyContinue)?.Source
if (-not $Iscc) {
    foreach ($cand in @(
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    )) {
        if (Test-Path $cand) { $Iscc = $cand; break }
    }
}
if (-not $Iscc) {
    throw "Inno Setup 6 (ISCC.exe) not found. Install via: winget install JRSoftware.InnoSetup"
}

Write-Host "=== Building Inno Setup Installer v$Version ===" -ForegroundColor Cyan
& $Iscc "/DAppVersion=$Version" (Join-Path $Root "packaging\installer\JeverationStudio.iss")
if ($LASTEXITCODE -ne 0) { throw "ISCC failed" }

$OutSetup = Join-Path $Root "dist\Jeveration-Studio-$Version-win64-setup.exe"
if (Test-Path $OutSetup) {
    $SumsPath = Join-Path $Root "dist\SHA256SUMS.txt"
    $Lines = @()
    if (Test-Path $SumsPath) {
        $Lines = @(Get-Content $SumsPath | Where-Object { $_ -and $_ -notmatch [regex]::Escape((Split-Path $OutSetup -Leaf)) })
    }
    $Hash = (Get-FileHash $OutSetup -Algorithm SHA256).Hash.ToLower()
    $Lines += "$Hash  $(Split-Path $OutSetup -Leaf)"
    $Lines | Sort-Object | Set-Content $SumsPath -Encoding ASCII
    Write-Host "Built: $OutSetup" -ForegroundColor Green
}
