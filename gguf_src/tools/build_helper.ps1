# Build llama.cpp's shared libs + the Jeveration helper (gguf_src/tools/jev-backbone.exe) on Windows.
# Run from the repository root with Visual Studio 2022 (BuildTools/Community/Pro/Ent) and CUDA Toolkit:
#   pwsh gguf_src/tools/build_helper.ps1 [-Cuda] [-CudaArch "89"]
param(
    [switch]$Cuda,
    [string]$CudaArch = "89"
)
$ErrorActionPreference = "Stop"

# Auto-detect Visual Studio 2022 vcvars64.bat via vswhere or standard paths
$vcvars = ""
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
if (Test-Path -LiteralPath $vswhere) {
    $vsRoot = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2>$null | Select-Object -First 1
    if ($vsRoot) {
        $cand = Join-Path $vsRoot "VC\Auxiliary\Build\vcvars64.bat"
        if (Test-Path -LiteralPath $cand) { $vcvars = $cand }
    }
}
if (-not $vcvars) {
    foreach ($ed in @("BuildTools", "Community", "Professional", "Enterprise")) {
        $cand = "C:\Program Files (x86)\Microsoft Visual Studio\2022\$ed\VC\Auxiliary\Build\vcvars64.bat"
        if (Test-Path -LiteralPath $cand) { $vcvars = $cand; break }
        $cand64 = "C:\Program Files\Microsoft Visual Studio\2022\$ed\VC\Auxiliary\Build\vcvars64.bat"
        if (Test-Path -LiteralPath $cand64) { $vcvars = $cand64; break }
    }
}
if (-not $vcvars) { throw "Visual Studio 2022 C++ Build Tools (vcvars64.bat) not found." }

# Auto-detect CUDA Toolkit (CUDA_PATH, nvcc on PATH, or newest installed CUDA v12/v13)
$cudaHome = $env:CUDA_PATH
if (-not $cudaHome -or -not (Test-Path -LiteralPath (Join-Path $cudaHome "bin\nvcc.exe"))) {
    $nvccCmd = Get-Command nvcc -ErrorAction SilentlyContinue
    if ($nvccCmd) {
        $cudaHome = Split-Path (Split-Path $nvccCmd.Source -Parent) -Parent
    } else {
        $cudaDirs = Get-ChildItem "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending
        foreach ($d in $cudaDirs) {
            if (Test-Path -LiteralPath (Join-Path $d.FullName "bin\nvcc.exe")) { $cudaHome = $d.FullName; break }
        }
    }
}
if ($Cuda -and (-not $cudaHome -or -not (Test-Path -LiteralPath (Join-Path $cudaHome "bin\nvcc.exe")))) {
    throw "CUDA Toolkit (nvcc.exe) not found. Install CUDA Toolkit 12.8+ or omit -Cuda for CPU build."
}

$src = "third_party\llama.cpp"
if (-not (Test-Path -LiteralPath $src)) {
    New-Item -ItemType Directory -Path "third_party" -Force | Out-Null
    git clone https://github.com/ggml-org/llama.cpp $src
    if ($LASTEXITCODE -ne 0) { throw "Failed to clone ggml-org/llama.cpp" }
    git -C $src checkout 918fe468dbaae80bcdaf975c1b368023f2578ead
}
$build = "$src\build"

$cudaFlag = if ($Cuda) { "-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=$CudaArch" } else { "" }
$cudaEnvCmd = if ($Cuda) { "set `"CUDA_PATH=$cudaHome`" && " } else { "" }

& cmd /c "`"$vcvars`" && ${cudaEnvCmd}cmake -G Ninja -S $src -B $build -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_SERVER=OFF $cudaFlag && cmake --build $build -j $env:NUMBER_OF_PROCESSORS --target llama llama-quantize"
if ($LASTEXITCODE -ne 0) { throw "llama.cpp build failed" }

& cmd /c "`"$vcvars`" && cl /O2 /std:c++17 /EHsc /I $src\include /I $src\ggml\include gguf_src\tools\jev_backbone.cpp /link /LIBPATH:$build\ggml\src /LIBPATH:$build\src /LIBPATH:$build\bin ggml-base.lib ggml.lib llama.lib /OUT:gguf_src\tools\jev-backbone.exe"
if ($LASTEXITCODE -ne 0) { throw "helper build failed" }
foreach ($dll in @("ggml-base.dll", "ggml-cpu.dll", "ggml-cuda.dll", "ggml.dll", "llama.dll")) {
    if (Test-Path "$build\bin\$dll") { Copy-Item "$build\bin\$dll" "gguf_src\tools\$dll" -Force }
}
"built gguf_src\tools\jev-backbone.exe" + $(if ($Cuda) { " (CUDA: $cudaHome)" } else { " (CPU)" })
