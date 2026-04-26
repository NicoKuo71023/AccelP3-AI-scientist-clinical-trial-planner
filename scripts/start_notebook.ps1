$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = (Join-Path $projectRoot "src")
$env:JUPYTER_RUNTIME_DIR = (Join-Path $projectRoot ".jupyter\runtime")
$env:JUPYTER_DATA_DIR = (Join-Path $projectRoot ".jupyter\data")
$env:JUPYTER_CONFIG_DIR = (Join-Path $projectRoot ".jupyter\config")
$env:IPYTHONDIR = (Join-Path $projectRoot ".jupyter\ipython")
$env:JUPYTER_ALLOW_INSECURE_WRITES = "true"

New-Item -ItemType Directory -Force -Path $env:JUPYTER_RUNTIME_DIR, $env:JUPYTER_DATA_DIR, $env:JUPYTER_CONFIG_DIR, $env:IPYTHONDIR | Out-Null

& ".\.venv\Scripts\python.exe" -m notebook notebooks
