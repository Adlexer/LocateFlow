# LocateFlow 环境准备（Windows）：创建 .venv 并安装平台依赖（不安装 torch/transformers/ultralytics）
param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$venv = Join-Path $root '.venv'
if (-not (Test-Path $venv)) {
  Write-Host "creating venv: $venv"
  & $Python -m venv $venv
}
$py = Join-Path $venv 'Scripts\python.exe'
& $py -m pip install --upgrade pip
& $py -m pip install -e "$root[dev]"
Write-Host "setup done: $venv"