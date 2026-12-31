<#
.SYNOPSIS
    Automated Windows Setup for Jeveration Studio.
.DESCRIPTION
    Creates the Python 3.12 `.venv`, installs PyTorch (CUDA 12.8) + Studio runtime dependencies,
    downloads model weights/tokenizer/CLIP/GGUF from Hugging Face, and builds `jev-backbone.exe`.
#>
[CmdletBinding()]
param(
    [switch]$NonInteractive,
    [switch]$SkipDownload,
    [switch]$SkipBuild,
    [switch]$WithBackbone = $true,
    [switch]$StartApp
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "=== Jeveration Studio Setup (Windows) ===" -ForegroundColor Cyan

# 1. Locate Python 3.12+
$PyCmd = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    try { & py -3.12 -c "import sys; assert sys.version_info >= (3,12)" 2>$null; if ($LASTEXITCODE -eq 0) { $PyCmd = @("py", "-3.12") } } catch {}
}
if (-not $PyCmd -and (Get-Command python -ErrorAction SilentlyContinue)) {
    & python -c "import sys; assert sys.version_info >= (3,12)" 2>$null
    if ($LASTEXITCODE -eq 0) { $PyCmd = @("python") }
}
if (-not $PyCmd) {
    throw "Python 3.12+ is required. Install Python 3.12 (https://python.org) and re-run setup.ps1."
}

# 2. Create .venv if absent
$VenvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPy)) {
    Write-Host "[1/4] Creating .venv virtual environment..." -ForegroundColor Yellow
    if ($PyCmd.Count -gt 1) {
        & $PyCmd[0] $PyCmd[1] -m venv .venv
    } else {
        & $PyCmd[0] -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) { throw "Failed to create .venv" }
} else {
    Write-Host "[1/4] .venv already exists." -ForegroundColor Green
}

# 3. Install dependencies + PyTorch CUDA
Write-Host "[2/4] Upgrading pip & installing dependencies..." -ForegroundColor Yellow
& $VenvPy -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }

& $VenvPy -c "import torch; assert torch.cuda.is_available()" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "      Installing PyTorch 2.7.1 + CUDA 12.8..." -ForegroundColor Yellow
    & $VenvPy -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
    if ($LASTEXITCODE -ne 0) { throw "PyTorch CUDA install failed" }
}

& $VenvPy -m pip install -r (Join-Path $Root "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "requirements.txt install failed" }

# 4. Download models
if (-not $SkipDownload) {
    Write-Host "[3/4] Downloading Jeveration weights & public models..." -ForegroundColor Yellow
    $wb = if ($WithBackbone) { "True" } else { "False" }
    & $VenvPy -c "from ui.setup_checks import _download_models; import sys; sys.exit(_download_models(with_backbone=$wb, on_log=lambda s: print(s, end='')))"
    if ($LASTEXITCODE -ne 0) { throw "Model download failed" }
} else {
    Write-Host "[3/4] Skipping model download (-SkipDownload)." -ForegroundColor DarkGray
}

# 5. Build llama.cpp + jev-backbone helper
if (-not $SkipBuild) {
    $Helper = Join-Path $Root "gguf_src\tools\jev-backbone.exe"
    if (Test-Path $Helper) {
        Write-Host "[4/4] jev-backbone.exe already present." -ForegroundColor Green
    } else {
        Write-Host "[4/4] Building llama.cpp + jev-backbone.exe..." -ForegroundColor Yellow
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "gguf_src\tools\build_helper.ps1")
        if ($LASTEXITCODE -ne 0) { throw "build_helper.ps1 failed" }
    }
} else {
    Write-Host "[4/4] Skipping build (-SkipBuild)." -ForegroundColor DarkGray
}

Write-Host "`nSetup Verification:" -ForegroundColor Cyan
& $VenvPy (Join-Path $Root "setup_ui.py") --check

if ($StartApp) {
    Write-Host "Launching Jeveration Studio..." -ForegroundColor Green
    & $VenvPy (Join-Path $Root "app_ui.py")
}
