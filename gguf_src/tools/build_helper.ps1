# Build llama.cpp's shared libs + the Jeveration helper (gguf_src/tools/jev-backbone.exe) on Windows.
# Run from the repository root with the Visual Studio 2022 Build Tools and the CUDA v12.8 toolkit:
#   pwsh gguf_src/tools/build_helper.ps1 [-Cuda]
param([switch]$Cuda)
$ErrorActionPreference = "Stop"
$vcvars = "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
$cudaHome = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.8"
$src = "third_party\llama.cpp"
$build = "$src\build"

$cudaFlag = if ($Cuda) { "-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=89" } else { "" }
& cmd /c "`"$vcvars`" && set `"CUDA_PATH=$cudaHome`" && cmake -G Ninja -S $src -B $build -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLANA_BUILD_SERVER=OFF $cudaFlag && cmake --build $build -j $env:NUMBER_OF_PROCESSORS --target llama llama-quantize"
if ($LASTEXITCODE -ne 0) { throw "llama.cpp build failed" }

# the helper links the shared libraries (their .lib import files live in these folders, the DLLs in build\bin)
& cmd /c "`"$vcvars`" && cl /O2 /std:c++17 /EHsc /I $src\include /I $src\ggml\include gguf_src\tools\jev_backbone.cpp /link /LIBPATH:$build\ggml\src /LIBPATH:$build\src /LIBPATH:$build\bin ggml-base.lib ggml.lib llama.lib /OUT:gguf_src\tools\jev-backbone.exe"
if ($LASTEXITCODE -ne 0) { throw "helper build failed" }
foreach ($dll in @("ggml-base.dll", "ggml-cpu.dll", "ggml-cuda.dll", "ggml.dll", "llama.dll")) {
    if (Test-Path "$build\bin\$dll") { Copy-Item "$build\bin\$dll" "gguf_src\tools\$dll" -Force }
}
"built gguf_src\tools\jev-backbone.exe" + $(if ($Cuda) { " (CUDA)" } else { " (CPU)" })