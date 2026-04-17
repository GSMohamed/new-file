$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$venvDir = Join-Path $projectRoot ".venv_d"
$localPythonDir = Join-Path $projectRoot ".python312"
$localPythonExe = Join-Path $localPythonDir "tools\python.exe"
$nugetPackagePath = Join-Path $localPythonDir "python.nupkg"
$nugetZipPath = Join-Path $localPythonDir "python.zip"

function Ensure-LocalPython {
    if (Test-Path $localPythonExe) {
        return
    }

    Write-Host "Local Python runtime not found. Bootstrapping Python 3.12 in: $localPythonDir"
    if (-not (Test-Path $localPythonDir)) {
        New-Item -ItemType Directory -Path $localPythonDir | Out-Null
    }

    if (-not (Test-Path $nugetPackagePath)) {
        $url = "https://www.nuget.org/api/v2/package/python/3.12.10"
        Write-Host "Downloading Python package from: $url"
        Invoke-WebRequest -Uri $url -OutFile $nugetPackagePath
    }

    Copy-Item $nugetPackagePath $nugetZipPath -Force
    Expand-Archive -Path $nugetZipPath -DestinationPath $localPythonDir -Force

    if (-not (Test-Path $localPythonExe)) {
        throw "Local Python installation failed. Missing: $localPythonExe"
    }

    Write-Host "Local Python installed successfully."
}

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

$env:PYTHONNOUSERSITE = "1"
$env:PIP_CACHE_DIR = Join-Path $projectRoot ".pip-cache"
$env:TEMP = Join-Path $projectRoot ".temp"
$env:TMP = $env:TEMP
$env:HF_HOME = Join-Path $projectRoot ".hf-home"
$env:HUGGINGFACE_HUB_CACHE = Join-Path $projectRoot ".hf-home\hub"
$env:TRANSFORMERS_CACHE = Join-Path $projectRoot ".hf-home\transformers"
$env:TORCH_HOME = Join-Path $projectRoot ".torch-home"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"

Ensure-LocalPython

if (-not (Test-Path $venvDir)) {
    Write-Host "Creating local virtual environment: $venvDir"
    & $localPythonExe -m venv $venvDir
}
$venvPython = Join-Path $venvDir "Scripts\python.exe"

& $venvPython -m pip install --upgrade pip setuptools wheel
& $venvPython -m pip install -r requirements.txt

Write-Host "Setup complete on D."
Write-Host "Runtime: $localPythonExe"
Write-Host "Venv: $venvPython"
Write-Host "Run with: .\run_on_d.ps1"
