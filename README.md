# LocateFlow Annotation Platform

本地视觉数据闭环平台（LocateAnything VLM → YOLO 自动标注、人工裁决、学生训练、教师反馈与模型导出）。

- 规范：`PROJECT.md`（v1.0 Architecture Baseline）
- 阶段报告：`reports/`（00–11 + INDEX，UTF-8 无 BOM）
- 研究事实基线：`C:\Dev\locate_anything\reports\01–15`

## 目录

```text
app/            Layer 0-3：core(领域) / storage(Artifact Store+SQLite 索引) / pipeline(stages) / execution / api(Control Plane)
web/frontend/   Layer 4：React + TypeScript + Vite（源码骨架，需 npm install 后构建）
scripts/        环境与辅助脚本
configs/        平台配置
data/ models/ runs/ reports/ index/   Artifact Store（Filesystem=事实源，SQLite=索引）
tests/          单元/集成测试
```

## 快速开始（Windows）

```powershell
# 1) 创建虚拟环境并安装依赖
powershell -ExecutionPolicy Bypass -File .\scripts\setup_env.ps1
# 2) 启动平台（默认 127.0.0.1:8767）
.\run_platform.ps1
# 若 8767 被复核服务占用：$env:LF_PORT=8768; .\run_platform.ps1  （或 .\run_platform.ps1 -Port 8768）
```

WSL 侧：`bash scripts/setup_env.sh` → `LF_PORT=8768 bash run_platform.sh`。

## 端口约定

- `8767`：平台默认端口（PROJECT.md P0 验收）；当前被 200 图复核服务（research reviewer）占用，复核完成后平台接管。
- `5173`：Vite dev server（proxy `/api` → 8767）。

## 运行测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```