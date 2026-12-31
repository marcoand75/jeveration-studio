<#
.SYNOPSIS
    Build lightweight Windows executable bundle (`dist/JeverationStudio/JeverationStudio.exe`)
    and `dist/Jeveration-Studio-<VERSION>-win64-exe.zip`.
#>
[CmdletBinding()]
param([switch]$KeepBuild)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Version = (Get-Content (Join-Path $Root "VERSION") -Raw).Trim()
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

Write-Host "=== Building JeverationStudio.exe v$Version ===" -ForegroundColor Cyan
$DistDir = Join-Path $Root "dist\JeverationStudio"
$BuildDir = Join-Path $Root "build"
if (Test-Path $DistDir) { Remove-Item $DistDir -Recurse -Force }

& $Py -m PyInstaller --noconfirm --clean (Join-Path $Root "packaging\JeverationStudio.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

# Copy runtime scripts & launchers alongside EXE for full `.venv` delegation
foreach ($f in @("api.py","app_ui.py","setup_ui.py","setup.ps1","start.bat","JeverationStudio.vbs","generate.py","dense_predict.py","image_to_image.py","requirements.txt","VERSION","studio.toml","LICENSE.md","THIRD_PARTY_LICENSES.md","NOTICE","README.md","README.it.md")) {
    $src = Join-Path $Root $f
    if (Test-Path $src) { Copy-Item $src $DistDir -Force }
}

$ExeZip = Join-Path $Root "dist\Jeveration-Studio-$Version-win64-exe.zip"
if (Test-Path $ExeZip) { Remove-Item $ExeZip -Force }
Compress-Archive -Path "$DistDir\*" -DestinationPath $ExeZip -CompressionLevel Optimal

# Update SHA256SUMS.txt
$SumsPath = Join-Path $Root "dist\SHA256SUMS.txt"
$Lines = @()
if (Test-Path $SumsPath) {
    $Lines = @(Get-Content $SumsPath | Where-Object { $_ -and $_ -notmatch [regex]::Escape((Split-Path $ExeZip -Leaf)) })
}
$Hash = (Get-FileHash $ExeZip -Algorithm SHA256).Hash.ToLower()
$Lines += "$Hash  $(Split-Path $ExeZip -Leaf)"
$Lines | Sort-Object | Set-Content $SumsPath -Encoding ASCII

if (-not $KeepBuild -and (Test-Path $BuildDir)) {
    Remove-Item $BuildDir -Recurse -Force
}

$SizeMB = [math]::Round((Get-Item $ExeZip).Length / 1MB, 1)
Write-Host "Built: $ExeZip ($SizeMB MB)" -ForegroundColor Green
