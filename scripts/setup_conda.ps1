# LocateFlow conda 环境安装脚本（Windows，非 WSL）
# 1) 创建 conda env locateflow（python 3.10）
# 2) 安装 PyTorch cu130 构建（RTX 5060 Ti / sm_120 / CUDA 13.0）
# 3) pip install -r requirements.txt（可选 -Dev 安装开发依赖）
param([switch]$Dev)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$conda = 'C:\ProgramData\miniforge3\Scripts\conda.exe'
$envName = 'locateflow'

if (-not (Test-Path $conda)) { Write-Error "conda not found: $conda"; exit 1 }

$envs = & $conda env list
if ($envs -notmatch "\s$envName\s") {
  Write-Host "creating conda env: $envName (python 3.10)"
  & $conda create -n $envName python=3.10 -y
} else {
  Write-Host "conda env $envName already exists"
}

$py = Join-Path $env:CONDA_ENVS "$envName\python.exe"
if (-not (Test-Path $py)) {
  # 环境目录可能在 C:\Conda\Envs 或 miniforge envs_dirs
  $candidates = @("C:\Conda\Envs\$envName\python.exe", "C:\ProgramData\miniforge3\envs\$envName\python.exe")
  $py = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $py) { Write-Error "python not found for env $envName"; exit 1 }
Write-Host "env python: $py"

& $py -m pip install --upgrade pip
Write-Host "installing torch cu130 (may be large)..."
& $py -m pip install torch==2.9.0+cu130 torchvision==0.24.0+cu130 --index-url https://download.pytorch.org/whl/cu130
Write-Host "installing requirements..."
if ($Dev) {
  & $py -m pip install -r (Join-Path $root 'requirements-dev.txt')
} else {
  & $py -m pip install -r (Join-Path $root 'requirements.txt')
}
Write-Host "setup done -> $py"