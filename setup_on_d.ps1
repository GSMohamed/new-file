$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$venvDir = Join-Path $projectRoot ".venv_d"
$localPythonDir = Join-Path $projectRoot ".python312"
$installerPath = Join-Path $projectRoot "python-installer.exe"
$localPythonExe = Join-Path $localPythonDir "python.exe"

function Ensure-LocalPython {
    if (Test-Path $localPythonExe) {
        return
    }

    Write-Host "Local Python runtime not found. Bootstrapping Python 3.12 in: $localPythonDir"
    if (-not (Test-Path $localPythonDir)) {
        New-Item -ItemType Directory -Path $localPythonDir | Out-Null
    }

    if (-not (Test-Path $installerPath)) {
        $url = "https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe"
        Write-Host "Downloading Python installer from: $url"
        Invoke-WebRequest -Uri $url -OutFile $installerPath
    }

    Write-Host "Running Python installer silently..."
    $process = Start-Process -FilePath $installerPath -ArgumentList "/quiet InstallAllUsers=0 Include_launcher=0 Include_test=0 SimpleInstall=1 TargetDir=`"$localPythonDir`"" -Wait -PassThru
    
    if ($process.ExitCode -ne 0) {
        throw "Python installer failed with exit code $($process.ExitCode)."
    }

    $localExe = Join-Path $localPythonDir "python.exe"
    if (-not (Test-Path $localExe)) {
        throw "Local Python installation failed. Missing: $localExe"
    }

    # Ensure tools path is correct for the rest of the script (though the exe is now at the root of .python312)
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
