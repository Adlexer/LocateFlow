# 01 架构基线（六层架构 / 核心实体 / 执行与编排）

- 日期：2026-08-16
- 承接：报告 00（总览与基线）
- 定位：将 PROJECT.md §1 架构与 §2 工程约束落盘为阶段设计基准；后续 P0–P7 全部以此为准
- 状态：done（架构冻结候选：Architecture Freeze Candidate）

---

## 0. 结论（TL;DR）

1. LocateFlow 采用**六层架构**：Domain → Storage → Execution → Control Plane → UI → Clients；核心抽象是"推进一个可审计的 Dataset/Model Run"，而不是"执行一个脚本"。
2. 存储坚持 **Filesystem = Source of Truth，SQLite = 索引**；不引入 PostgreSQL/Redis/Kafka/分布式组件。
3. 所有 GPU workload 必须经过 Execution Engine（Job Scheduler + GPU Lock），禁止 UI/Agent/shell 绕过。
4. 收敛反馈链：Prediction → Disagreement → Human Decision → Ground Truth → Student Improvement → Teacher Improvement → Prediction。

---

## 1. 系统总览（PROJECT.md §1.1）

```text
Human(Web UI) → Control Plane(Project/Dataset/Run/Review/Training/Model/Evaluation/Reports)
              → Pipeline Engine(State Machine/Job Scheduler/Stage Executor/Artifact Manager)
              → Teacher Runtime(LocateAnything) | YOLO Runtime(Ultralytics) | Export Runtime(ONNX/TRT)
              → Artifact Store(Datasets/Annotations/Reviews/Models/Metrics/Reports)
              → CLI / Agent / Automation Clients（全部走 Control Plane API）
```

## 2. 六层架构（PROJECT.md §1.2）

| 层 | 职责 | 关键约束 |
|---|---|---|
| Layer 0 Domain | 核心实体与规则 | 不得依赖 FastAPI/React/shell/Agent/Ultralytics/LocateAnything |
| Layer 1 Storage | Filesystem=事实源；SQLite=搜索/索引 | 删除 SQLite 后可从 Artifact Store 重建 |
| Layer 2 Execution | Stage/Job/Scheduler/GPU Lock/Process/Logs/Checkpoint/Retry/Resume | 所有 GPU workload 必须经过此层 |
| Layer 3 Control Plane | Project/Dataset/Run/Review/Training/Model/Evaluation/Report API | UI/CLI/Agent 不得绕过 |
| Layer 4 Web UI | Dashboard/Projects/Datasets/Runs/Review/Training/Models/Evaluation/Reports/Settings | 普通用户入口 |
| Layer 5 Clients | Web UI / CLI / Agent Skill / Future Automation | 都是 Control Plane Client |

核心实体（Layer 0）：Project、Dataset、DatasetVersion、Annotation、Review、Decision、GroundTruth、Run、Stage、TrainingRecipe、Model、Evaluation、Metric、Artifact、Report。

## 3. 关键实体模型

### 3.1 Project（§1.3）
- 最高级业务实体，示例 `elevator_two_wheel`；包含 Classes / Dataset Versions / Teacher Versions / Student Versions / Pipeline Config / Runs / Reviews / Metrics / Reports。
- Project 不包含具体图片数据本身。

### 3.2 Run（§1.10–1.12）
- Run = 可复现边界：绑定 project / dataset snapshot / teacher version / student version / pipeline config / environment / code revision / random seed。
- 目录：`run.json / config.yaml / state.json / logs/ / artifacts/ / metrics/ / decisions/ / report/`。
- 标准状态机：CREATED → QUEUED → RUNNING → WAITING_REVIEW → REVIEWING → WAITING_TRAINING → TRAINING → EVALUATING → COMPLETED；异常态 FAILED / CANCELLED / ROLLED_BACK。
- 标准 Pipeline（非每轮全跑）：INIT → SAMPLE → TEACHER_ANNOTATE → STUDENT_INFER → CROSSCHECK → REVIEW → BUILD_GT → TRAIN_STUDENT → EVALUATE_STUDENT → PREPARE_TEACHER_FEEDBACK → TRAIN_TEACHER → EVALUATE_TEACHER → PROMOTE_TEACHER → CONVERGENCE_CHECK → EXPORT。
- 示例：Review-only Run = REVIEW → BUILD_GT。

### 3.3 幂等性（§1.13）
每个 Stage 定义 input artifact / output artifact / fingerprint（SHA256(inputs+config+code_version)）；输出存在且 fingerprint 相同 → SKIP，否则 EXECUTE。

## 4. 调度与资源（§1.14–1.15）

- 硬件：RTX 5060 Ti 16GB；Teacher 训练 / Teacher 推理 / YOLO 训练不可安全并发。
- Job Queue：QUEUED/RUNNING/SUCCEEDED/FAILED/CANCELLED；资源字段 gpu_id/gpu_memory/cpu/ram；默认 GPU concurrency=1。
- GPU Lock：Teacher 推理、Teacher LoRA、YOLO 训练、TRT export 都必须通过 GPU Resource Manager 获取资源。

## 5. 模型注册（§1.16–1.18）

- Teacher Registry：`models/teachers/`，如 `LocateAnything-3B-base / -tw-v1 / -tw-v2`；状态 CANDIDATE/VALIDATED/ACTIVE/REJECTED/ARCHIVED；promotion 必须通过 regression gate。
- Student Registry：`models/students/`，如 `YOLO26s-tw-v1/v2/v3`；必须记录 dataset/recipe/checkpoint/evaluation/export/deployment target。
- Model 生命周期：TRAINING → CANDIDATE → VALIDATED → RELEASED → ARCHIVED；失败 REJECTED。模型不可覆盖历史版本。

## 6. API / CLI / UI（§1.29–1.34）

- API 第一版：projects / datasets / runs（start/pause/resume/cancel/retry/rollback）/ reviews（queue + decision）/ training（student/teacher）/ models（promote/rollback）/ evaluations / reports；API 尽量幂等。
- CLI：`locateflow run create/start/status`、`review open`、`train student/teacher`、`eval`、`model list/promote`——CLI 与 UI 使用相同 API。
- UI：React + TypeScript + Vite；Backend FastAPI + Pydantic；Review UI 必须支持 image zoom/bbox overlay/Teacher+YOLO+GT 三层/键盘快捷键/accept/modify/delete/add/merge/split/empty/skip，并自动标记 class mismatch / teacher only / student only / fragmentation / low IoU。

## 7. 工程约束（PROJECT.md §2）

- Runtime：Windows 11（浏览器/人工审核/launcher）+ WSL2 Ubuntu 22.04（教师/YOLO/训练/推理/评估/导出）；Python 3.10+。
- 环境：`locate_anything_sft`（torch 2.9.0+cu130 / transformers 4.57.1 / deepspeed 0.15.4）、`yolo`（ultralytics ≥8.4 / YOLO26）、平台自身 `locateflow`（不直接依赖 torch/transformers/ultralytics）。
- 禁止重基础设施：Kubernetes/Airflow/Ray/Kafka/Redis/Celery/PostgreSQL/微服务（§2.4）。
- 安全：默认 localhost 127.0.0.1，不默认监听 0.0.0.0（§4）。

## 8. 与研究的映射（关键）

| 工程层 | 研究侧已有资产（locate_anything） |
|---|---|
| Teacher Runtime | `scripts/annotation/annotate_yolo.py`、`scripts/infer/infer.py`、`scripts/train/train_lora.sh` |
| YOLO Runtime | `scripts/yolo/{train_yolo.sh,infer_yolo.py,export_yolo.py}`、`~/data/yolo_runs/tw_run_v3` |
| Crosscheck | `scripts/loop/cross_check.py`（best-IoU 分歧分析） |
| Review | `scripts/elevator/make_review_artifacts.py` + reviewer.html、`apply_review.py`、`eval_review.py` |
| 迁移策略 | 第一阶段 Adapter 包装（§1.28：wrap → refactor → move → remove） |

## 9. 风险与权衡

1. 六层架构对单机项目偏"重"，但换来 UI/CLI/Agent 三端一致性，避免研究阶段脚本散乱重演（代价：P0–P2 前期工程量增加）。
2. GPU 串行是硬约束：Job Scheduler 必须显式建模 GPU 占用，否则并发会 OOM（研究期曾因顶格显存差点炸掉宿主，reports/06）。
3. SQLite 仅作索引：要求 Filesystem 布局严格规范，任何 SQLite 损坏可通过 reindex 恢复，不能反过来依赖库。

## 10. 下一步

- P0 开始前先冻结本报告：验收架构图与代码布局（PROJECT.md §1.40）一致。
- 各阶段（P0–P7）以此架构为唯一基线，任何偏差需回到本报告评审。

## 11. 关联

- PROJECT.md：§1（全部）、§2、§4、§11
- 研究报告：locate_anything reports/10（闭环设计）、09（YOLO 框架）
---

## 12. 运行时策略偏差注记（2026-08-16 用户指令）

- 用户指令：**配合本地 conda 环境使用；非特殊情况不再涉及 WSL**。
- 偏差：PROJECT.md §2.2/§2.3 原定 Teacher/YOLO 运行于 WSL；现收敛为本机 conda 环境 `locateflow`（Windows，C:\Conda\Envs\locateflow\python.exe，python 3.10）。
- 依赖：requirements.txt（设计清单）+ requirements.lock.txt（精确锁定）；学生 ultralytics 8.4.118 / torch 2.9.0+cu130；教师 transformers 4.57.1 / peft 0.12.0。
- 例外：deepspeed（教师 LoRA 训练）在 Windows 官方支持有限，如确需按特殊场景另行评估；flash-attn 在 Windows 无轮子，教师推理回退 sdpa/eager。
- 平台自身依赖仍与运行时隔离（requirements.txt 注释分节），但物理上同环境共存，属工程取舍。
### 12.1 策略修订（2026-08-16：WSL 优先 + Windows conda 回退）

- 上表"本地 conda、非 WSL"策略修订为 **WSL 优先、Windows conda 回退**（详见 reports/12）。
- 原因：本项目为本地自用工具（不具推广性），WSL 的研究栈对齐 + deepSpeed/flash-attn 可用收益 > 双环境维护成本。
- 落地：`app/execution/runtime.py`（auto 探测回退）；configs/locateflow.yaml 环境矩阵；WSL `locate_anything_sft`/`yolo` 复用、WSL `locateflow` 新建。