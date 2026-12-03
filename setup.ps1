# Jeveration Studio — CLI setup (same actions as the Setup launcher, without a browser).
#   pwsh setup.ps1                 # check, then: venv, wheels, download (asks), llama.cpp build
#   pwsh setup.ps1 -NoDownload     # skip the ~17 GB model download
#   pwsh setup.ps1 -NoBuild        # skip the llama.cpp build
param(
    [switch]$NoDownload,
    [switch]$NoBuild,
    [switch]$NoPrompt
)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"

function Show-Checks { & $py -c "from ui.setup_checks import checks; [print(('OK  ' if r['ok'] else 'MISS'), ' ', r['name']) for r in checks()]" }

Write-Host "== Jeveration Studio setup =="
Write-Host "current requirements:"
Show-Checks

if (-not (Test-Path $py)) {
    $base = $env:JEV_PYTHON ?? "py"
    & $base -3.12 -m venv (Join-Path $root ".venv")
    if ($LASTEXITCODE -ne 0) { throw "cannot create the venv (set JEV_PYTHON to a Python 3.12)" }
}

& $py -m pip install --quiet --upgrade pip | Out-Null

Write-Host "installing the Python requirements (torch CUDA ~3 GB first time)..."
& $py -c "from ui.setup_checks import ACTIONS; ACTIONS['install_requirements']()"
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

if (-not $NoDownload) {
    $backbone = "n"
    if (-not $NoPrompt) {
        $reply = Read-Host "Download the PyTorch Qwen3.5-4B backbone too? 8.7 GB (needed for dense prediction / pytorch engine) [y/N]"
        $backbone = if ($reply -match '^(y|yes)$') { "y" } else { "n" }
    }
    & $py -c "from ui.setup_checks import ACTIONS; ACTIONS['download_models'](with_backbone=('$backbone' -eq 'y'))"
    if ($LASTEXITCODE -ne 0) { throw "model download failed (rerun to resume)" }
}

if (-not $NoBuild) {
    Write-Host "building llama.cpp + the helper (cmake + MSVC + CUDA toolkit)..."
    & $py -c "from ui.setup_checks import ACTIONS; ACTIONS['build_llama_cpp']()"
    if ($LASTEXITCODE -ne 0) { throw "llama.cpp build failed" }
}

Write-Host "final requirements:"
Show-Checks
Write-Host "== done: 'python app_ui.py' (Studio UI)  or  'python api.py' (REST API) =="