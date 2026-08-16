# LocateFlow launcher（Windows）。默认 127.0.0.1:8767；可用 -Port 或 $env:LF_PORT 覆盖。
param([int]$Port = 8767)
$ErrorActionPreference = 'Stop'
if ($env:LF_PORT) { $Port = [int]$env:LF_PORT }
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$condaPy = 'C:\Conda\Envs\locateflow\python.exe'
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
if (Test-Path $condaPy) {
  $py = $condaPy
} elseif (Test-Path $venvPy) {
  $py = $venvPy
} else {
  Write-Error "python 不存在（conda env locateflow 或 .venv），请先执行 .\scripts\setup_conda.ps1"
  exit 1
}
$env:YOLO_CONFIG_DIR = Join-Path $root 'index\ultralytics'
Push-Location $root
try {
  & $py -m uvicorn app.api.main:app --host 127.0.0.1 --port $Port
} finally {
  Pop-Location
}
