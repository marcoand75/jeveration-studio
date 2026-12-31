<#
.SYNOPSIS
    Build complete portable Windows package (`dist/Jeveration-Studio-<VERSION>-win64-portable.zip`).
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Version = (Get-Content (Join-Path $Root "VERSION") -Raw).Trim()
$Stage = Join-Path $Root "dist\_portable_stage\Jeveration-Studio"
$OutZip = Join-Path $Root "dist\Jeveration-Studio-$Version-win64-portable.zip"

Write-Host "=== Building Portable Windows ZIP v$Version ===" -ForegroundColor Cyan
if (Test-Path (Split-Path $Stage -Parent)) { Remove-Item (Split-Path $Stage -Parent) -Recurse -Force }
New-Item -ItemType Directory -Force $Stage | Out-Null

# Include EXE bundle contents if built
$ExeDist = Join-Path $Root "dist\JeverationStudio"
if (Test-Path $ExeDist) {
    Copy-Item "$ExeDist\*" $Stage -Recurse -Force
}

$TopFiles = @(
    "api.py","app_ui.py","setup_ui.py","setup.ps1","setup.sh","start.bat","start.sh",
    "JeverationStudio.vbs","generate.py","dense_predict.py","image_to_image.py",
    "requirements.txt","studio.toml","VERSION","README.md","README.it.md",
    "CHANGELOG.md","CONTRIBUTING.md","CODE_OF_CONDUCT.md","SECURITY.md",
    "LICENSE.md","THIRD_PARTY_LICENSES.md","NOTICE"
)
foreach ($f in $TopFiles) {
    $src = Join-Path $Root $f
    if (Test-Path $src) { Copy-Item $src $Stage -Force }
}

foreach ($d in @("ui","jeveration","examples","tools")) {
    $src = Join-Path $Root $d
    if (Test-Path $src) {
        $dst = Join-Path $Stage $d
        Copy-Item $src $dst -Recurse -Force
        Get-ChildItem $dst -Recurse -Include "__pycache__","*.pyc" | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# Copy gguf_src without compiled host binaries or llama.cpp checkout
$ggufDst = Join-Path $Stage "gguf_src"
New-Item -ItemType Directory -Force $ggufDst | Out-Null
Get-ChildItem (Join-Path $Root "gguf_src") -Recurse | Where-Object {
    $_.FullName -notmatch "\\(__pycache__|ggml)(\\|$)" -and $_.Extension -notin @(".exe",".dll",".pyc")
} | ForEach-Object {
    $rel = $_.FullName.Substring((Join-Path $Root "gguf_src").Length + 1)
    $target = Join-Path $ggufDst $rel
    if ($_.PSIsContainer) { New-Item -ItemType Directory -Force $target | Out-Null }
    else { New-Item -ItemType Directory -Force (Split-Path $target -Parent) | Out-Null; Copy-Item $_.FullName $target -Force }
}

# Copy docs (excluding docs/site which deploys via GitHub Pages)
$docsDst = Join-Path $Stage "docs"
New-Item -ItemType Directory -Force $docsDst | Out-Null
Get-ChildItem (Join-Path $Root "docs") -Recurse | Where-Object {
    $_.FullName -notmatch "\\site(\\|$)"
} | ForEach-Object {
    $rel = $_.FullName.Substring((Join-Path $Root "docs").Length + 1)
    $target = Join-Path $docsDst $rel
    if ($_.PSIsContainer) { New-Item -ItemType Directory -Force $target | Out-Null }
    else { New-Item -ItemType Directory -Force (Split-Path $target -Parent) | Out-Null; Copy-Item $_.FullName $target -Force }
}

$StageParent = Split-Path $Stage -Parent
if (Test-Path $OutZip) { Remove-Item $OutZip -Force }
Compress-Archive -Path "$StageParent\*" -DestinationPath $OutZip -CompressionLevel Optimal
Remove-Item $StageParent -Recurse -Force

# Update SHA256SUMS.txt
$SumsPath = Join-Path $Root "dist\SHA256SUMS.txt"
$Lines = @()
if (Test-Path $SumsPath) {
    $Lines = @(Get-Content $SumsPath | Where-Object { $_ -and $_ -notmatch [regex]::Escape((Split-Path $OutZip -Leaf)) })
}
$Hash = (Get-FileHash $OutZip -Algorithm SHA256).Hash.ToLower()
$Lines += "$Hash  $(Split-Path $OutZip -Leaf)"
$Lines | Sort-Object | Set-Content $SumsPath -Encoding ASCII

$SizeMB = [math]::Round((Get-Item $OutZip).Length / 1MB, 1)
Write-Host "Built: $OutZip ($SizeMB MB)" -ForegroundColor Green
