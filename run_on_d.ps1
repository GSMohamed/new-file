$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$localPythonExe = Join-Path $projectRoot ".python312\tools\python.exe"
$venvPython = Join-Path $projectRoot ".venv_d\Scripts\python.exe"

$localDirs = @(
    ".pip-cache",
    ".temp",
    ".hf-home",
    ".torch-home"
)

foreach ($dir in $localDirs) {
    $path = Join-Path $projectRoot $dir
    if (-not (Test-Path $path)) {
        New-Item -ItemType Directory -Path $path | Out-Null
    }
}

# Keep all runtime/cache activity in D: project folder
$env:PYTHONNOUSERSITE = "1"
$env:PIP_CACHE_DIR = Join-Path $projectRoot ".pip-cache"
$env:TEMP = Join-Path $projectRoot ".temp"
$env:TMP = $env:TEMP
$env:HF_HOME = Join-Path $projectRoot ".hf-home"
$env:HUGGINGFACE_HUB_CACHE = Join-Path $projectRoot ".hf-home\hub"
$env:TRANSFORMERS_CACHE = Join-Path $projectRoot ".hf-home\transformers"
$env:TORCH_HOME = Join-Path $projectRoot ".torch-home"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"

if (-not (Test-Path $localPythonExe) -or -not (Test-Path $venvPython)) {
    Write-Host "Project-local Python/venv missing. Running setup_on_d.ps1..."
    & (Join-Path $projectRoot "setup_on_d.ps1")
}

& $venvPython -m streamlit run app.py
