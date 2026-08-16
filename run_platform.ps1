# LocateFlow launcher（Windows）。默认 127.0.0.1:8767；可用 -Port 或 $env:LF_PORT 覆盖。
param([int]$Port = 8767)
$ErrorActionPreference = 'Stop'
if ($env:LF_PORT) { $Port = [int]$env:LF_PORT }
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
  Write-Error "venv 不存在：$root\.venv，请先执行 .\scripts\setup_env.ps1"
  exit 1
}
Push-Location $root
try {
  & $py -m uvicorn app.api.main:app --host 127.0.0.1 --port $Port
} finally {
  Pop-Location
}