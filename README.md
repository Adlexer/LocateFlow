# LocateFlow Annotation Platform（v1.0.0）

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

## 快速开始（Windows，本地 conda —— 非特殊情况不使用 WSL）

```powershell
# 1) 创建 conda 环境 locateflow（python 3.10）并安装依赖（含 torch cu130，约 3GB）
powershell -ExecutionPolicy Bypass -File .\scripts\setup_conda.ps1 -Dev
# 2) 启动平台（默认 127.0.0.1:8767）
.\run_platform.ps1
# 若 8767 被复核服务占用：.\run_platform.ps1 -Port 8768
```

依赖管理：`requirements.txt`（设计清单）+ `requirements.lock.txt`（精确锁定）。

运行时策略（reports/12）：**WSL 优先 + Windows conda 回退（auto）**。
- WSL（GPU 运行时）：教师→`locate_anything_sft`、学生→`yolo`（复用研究验证环境）；平台→`locateflow`（新建，轻量）
- Windows conda（回退）：全部角色→`locateflow`（requirements.txt）
- 平台控制面始终在 Windows 侧运行；GPU workload 经 `app/execution/runtime.py` 自动分派

## 端口约定

- `8767`：平台默认端口（PROJECT.md P0 验收）；当前被 200 图复核服务（research reviewer）占用，复核完成后平台接管。
- `5173`：Vite dev server（proxy `/api` → 8767）。

## 运行测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
## v1.0 能力与 CLI

17 项能力（详见 reports/10 §9）：Web UI / Dataset / Run / Review / GT / YOLO 训练 / 教师 LoRA / Model Registry / Evaluation / Convergence / Reports / CLI / Agent API / Resume / Idempotency / Rollback / Audit trail。

CLI（`scripts/lf_client.py`，零依赖，走 Control Plane API）：

```bash
python scripts/lf_client.py run-create <project_id> --stages SAMPLE TEACHER_ANNOTATE CROSSCHECK REVIEW --config '{"source_dir":"C:/Data/datasets/elevator_test_pool","count":10,"seed":7}'
python scripts/lf_client.py run-start <run_id>
python scripts/lf_client.py review-get <run_id>
python scripts/lf_client.py review-decision <run_id> <image> accept --box-id 1
python scripts/lf_client.py train-student <project_id> --data-yaml C:/Data/datasets/yolo_detect_tw2k/data.yaml
python scripts/lf_client.py eval <project_id> --model <best.pt> --data-yaml C:/Data/datasets/yolo_detect_tw2k/data.yaml
python scripts/lf_client.py model-promote <model_id> --kind student
python scripts/lf_client.py convergence
```

Agent 接入：`skills/annotation-yolo-loop/SKILL.md`（Agent 仅经 API 操作，不直接修改 Artifact，PROJECT.md §1.34/§10-E）。

E2E 冒烟：`python scripts/e2e_smoke.py`（10-images tiny fixture 全管线，PROJECT.md §6.3）。