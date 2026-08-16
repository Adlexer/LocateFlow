# PROJECT --- LocateFlow Annotation Platform

> **Project Name:** LocateFlow Annotation Platform\
> **Codename:** LocateFlow\
> **Version:** v1.0 Architecture Baseline\
> **Status:** Architecture Freeze Candidate\
> **Primary Runtime:** Windows 11 + WSL2 / Ubuntu 22.04\
> **Primary Language:** Python 3.10+ / TypeScript\
> **Primary Use Case:** LocateAnything VLM → YOLO
> 自动标注、人工裁决、学生训练、教师反馈与模型导出的本地闭环平台

------------------------------------------------------------------------

# 0. Executive Summary

## 0.1 Project Definition

LocateFlow 是一个运行于当前 Windows + WSL
工作环境中的**本地视觉数据闭环平台**。

它不是：

-   一个 Agent Skill 集合；
-   一组 shell/python 脚本；
-   一个单纯的 Reviewer；
-   一个 YOLO 训练器；
-   一个 VLM 推理 Demo。

它是一个统一的：

> **Dataset → Annotation → Review → Ground Truth → Training → Evaluation
> → Model → Feedback → Next Iteration**

闭环系统。

最终用户可以完全脱离 Agent，通过 Web UI 完成：

``` text
创建项目
  ↓
导入/注册数据集
  ↓
创建 Annotation Run
  ↓
Teacher 自动标注
  ↓
YOLO Student 自动交叉校验
  ↓
生成 Review Queue
  ↓
人工审核
  ↓
生成 Ground Truth
  ↓
YOLO 重训
  ↓
Evaluation
  ↓
Teacher LoRA Feedback
  ↓
Teacher Regression
  ↓
发布新 Teacher
  ↓
下一轮 Annotation
```

Agent 只是 LocateFlow 的一个客户端。

CLI、Web UI、Agent 必须最终调用**同一套 Domain Model + Pipeline Engine +
Control Plane API**。

------------------------------------------------------------------------

# 0.2 Design Principle

LocateFlow 的核心设计原则：

1.  **Run 是可复现边界**
2.  **Dataset Manifest 是数据事实源**
3.  **Artifact 是实验事实源**
4.  **Decision Log 是人工裁决事实源**
5.  **Pipeline State 是执行事实源**
6.  **Model Registry 是模型生命周期事实源**
7.  **SQLite 仅作为索引，不作为事实源**
8.  **Agent 不拥有工作流状态**
9.  **UI 不直接调用底层训练脚本**
10. **现有 scripts 第一阶段通过 Adapter 接入，不立即推倒重写**
11. **任何自动化操作必须可审计、可恢复、可回滚**
12. **所有模型质量结论必须来自独立 GT，而不能把 Teacher 伪标签当作真实
    GT**
13. **平台优先保证当前单机环境下的稳定性，不为跨平台、分布式、多租户提前付出复杂度**

------------------------------------------------------------------------

# 0.3 Current Domain

当前正式研究域：

``` text
Two-Wheel Vehicle Detection
```

类别：

``` text
0: scooter
1: bicycle
```

语义范围：

-   `scooter`：electric scooter / electric two-wheel scooter
-   `bicycle`：bicycle / ebike-like bicycle

当前明确排除：

``` text
gas cylinder
battery
```

原因：

-   Teacher 对煤气罐 / 电瓶区分能力不足；
-   多类别命名混淆已经成为主要噪声源；
-   当前阶段的目标是验证两轮车 Teacher → Student → Human → GT 闭环。

未来如需扩展类别，必须创建新的 Dataset / Project
Version，不允许直接污染当前两轮车闭环。

------------------------------------------------------------------------

# 0.4 Current Validated Baseline

截至 2026-08-16：

### Teacher

``` text
LocateAnything ~3.83B
Base Model:
~/data/models/LocateAnything-3B

LoRA:
~/data/lora_gas/run_v{n}
```

### Student

``` text
YOLO26s
Ultralytics 8.4.118

Environment:
WSL conda / yolo
```

### Current Student v3

``` text
batch=32
lr=0.005
freeze=10
best checkpoint ≈ epoch 49
```

人工 GT validation：

``` text
mAP50       = 0.995
mAP50-95    = 0.954
Precision   = 0.924
Recall      = 0.979
```

### Independent Test

``` text
Images: 200
Teacher boxes: 343

Teacher / YOLO:
agree       = 190
mismatch    = 40
teacher_only= 114
yolo_only   = 49

Current agreement:
55.2%
```

该 200 图数据集尚未完成最终人工 GT，因此：

> **55.2% 只能作为 disagreement mining 指标，不能作为最终模型准确率。**

------------------------------------------------------------------------

# 1. Architecture

## 1.1 System Overview

``` text
                         ┌─────────────────────┐
                         │       Human         │
                         │      Web UI         │
                         └──────────┬──────────┘
                                    │
                         ┌──────────▼──────────┐
                         │    Control Plane    │
                         │                     │
                         │ Project             │
                         │ Dataset             │
                         │ Run                 │
                         │ Review              │
                         │ Training            │
                         │ Model Registry      │
                         │ Evaluation          │
                         │ Reports             │
                         └──────────┬──────────┘
                                    │
                         ┌──────────▼──────────┐
                         │  Pipeline Engine    │
                         │                     │
                         │ State Machine       │
                         │ Job Scheduler       │
                         │ Stage Executor      │
                         │ Artifact Manager     │
                         └──────────┬──────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              │                     │                     │
              ▼                     ▼                     ▼
       Teacher Runtime       YOLO Runtime          Export Runtime
       LocateAnything        Ultralytics           ONNX/TRT
              │                     │                     │
              └─────────────────────┼─────────────────────┘
                                    │
                         ┌──────────▼──────────┐
                         │   Artifact Store    │
                         │                     │
                         │ Datasets            │
                         │ Annotations         │
                         │ Reviews             │
                         │ Models              │
                         │ Metrics             │
                         │ Reports             │
                         └─────────────────────┘

              ┌───────────────────────────────────────────┐
              │ CLI / Agent / Automation Clients          │
              │           ↓                               │
              │       Control Plane API                   │
              └───────────────────────────────────────────┘
```

## 1.2 Architectural Layers

LocateFlow 分为六层：

``` text
Layer 0  Domain
Layer 1  Storage
Layer 2  Execution
Layer 3  Control Plane
Layer 4  UI
Layer 5  Agent / CLI Clients
```

### Layer 0 --- Domain

核心实体：

``` text
Project
Dataset
DatasetVersion
Annotation
Review
Decision
GroundTruth
Run
Stage
TrainingRecipe
Model
Evaluation
Metric
Artifact
Report
```

该层不得依赖：

-   FastAPI
-   React
-   shell
-   Agent
-   Ultralytics
-   LocateAnything

### Layer 1 --- Storage

默认：

``` text
Filesystem = Source of Truth
SQLite     = Search / Index
```

不引入：

-   PostgreSQL
-   Redis
-   Object Storage
-   Kafka
-   Distributed DB

除非未来需求明确突破当前单机模型。

### Layer 2 --- Execution

负责：

``` text
Stage
Job
Scheduler
GPU Lock
Process
Logs
Checkpoint
Retry
Resume
```

所有 GPU workload 必须经过 Execution Engine。

### Layer 3 --- Control Plane

提供：

``` text
Project API
Dataset API
Run API
Review API
Training API
Model API
Evaluation API
Report API
```

UI、CLI、Agent 不得绕过 Control Plane 直接操作 Run 状态。

### Layer 4 --- Web UI

普通用户操作入口：

``` text
Dashboard
Projects
Datasets
Runs
Review
Training
Models
Evaluation
Reports
Settings
```

### Layer 5 --- Clients

包括：

``` text
Web UI
CLI
Agent Skill
Future Automation
```

它们都是 Control Plane Client。

------------------------------------------------------------------------

# 1.3 Project

Project 是最高级业务实体。

示例：

``` text
elevator_two_wheel
```

包含：

``` text
Project
 ├── Classes
 ├── Dataset Versions
 ├── Teacher Versions
 ├── Student Versions
 ├── Pipeline Config
 ├── Runs
 ├── Reviews
 ├── Metrics
 └── Reports
```

Project 不包含具体图片数据本身。

------------------------------------------------------------------------

# 1.4 Dataset Model

Dataset 分为：

``` text
Dataset
  └── DatasetVersion
```

例如：

``` text
elevator_tw
├── v1
├── v2
├── v3
└── independent_test_v1
```

禁止继续使用：

``` text
detect_v2
tw2k
yolo_detect_tw
```

作为新的系统实体命名。

历史目录保留，但必须通过 Manifest 注册。

------------------------------------------------------------------------

# 1.5 Dataset Manifest

Manifest 是 Dataset 的单一事实源。

推荐：

``` text
datasets/manifests/<dataset_id>/<version>.json
```

Schema：

``` json
{
  "schema_version": "1.0",
  "dataset_id": "elevator_tw",
  "version": "v3",
  "project_id": "elevator_two_wheel",

  "parent": {
    "dataset_id": "elevator_tw",
    "version": "v2"
  },

  "purpose": "training",

  "classes": [
    {
      "id": 0,
      "name": "scooter"
    },
    {
      "id": 1,
      "name": "bicycle"
    }
  ],

  "images": [
    {
      "id": "sha256:...",
      "path": "C:/Data/...",
      "width": 1920,
      "height": 1080,

      "annotations": [
        {
          "id": "ann_000001",
          "source": "human",
          "model_version": null,
          "class_id": 0,
          "bbox": [0.1, 0.2, 0.3, 0.4]
        }
      ]
    }
  ]
}
```

必须记录：

``` text
image identity
source
annotation provenance
model version
review status
dataset version
parent version
```

------------------------------------------------------------------------

# 1.6 Annotation Provenance

每个 annotation 必须可以追溯：

``` text
Annotation
    ↓
Source
    ↓
Run
    ↓
Model
    ↓
Dataset
```

Source 类型：

``` text
teacher
student
human
imported
derived
```

例如：

``` json
{
  "source": "teacher",
  "model_id": "locateanything_tw_v0",
  "run_id": "tw_iter_0003"
}
```

------------------------------------------------------------------------

# 1.7 Review Model

Review 不直接修改原始 Annotation。

采用：

``` text
Original Annotation
        +
Decision Log
        ↓
Resolved Annotation
        ↓
Ground Truth
```

Decision 类型：

``` text
accept_teacher
accept_student
modify
delete
add
merge
split
empty_image
skip
```

Reason 类型：

``` text
class_confusion
false_positive
false_negative
fragmentation
duplicate
localization_error
human_override
other
```

所有人工操作必须记录。

------------------------------------------------------------------------

# 1.8 Review Queue

Review Queue 根据风险优先级排序。

优先级：

``` text
P0:
class mismatch

P1:
teacher_only

P1:
student_only

P2:
low IoU

P2:
fragmentation

P3:
agreement samples
```

目标不是让人工看全部数据，而是：

> **将有限人工预算集中到最有信息增益的 disagreement。**

------------------------------------------------------------------------

# 1.9 Ground Truth

Ground Truth 必须与 Teacher Label、Student Label 分离。

``` text
Teacher Label
Student Label
Human Decision
        ↓
Ground Truth
```

Ground Truth 是：

``` text
Model Evaluation
Convergence
Training
```

的最高可信标签。

Teacher 伪标签不得自动升级为 GT。

只有：

``` text
human reviewed
```

或者未来明确批准的高置信自动规则才能进入 GT。

------------------------------------------------------------------------

# 1.10 Run Model

Run 是 LocateFlow 最重要的可复现单位。

``` text
Run
├── run.json
├── config.yaml
├── state.json
├── logs/
├── artifacts/
├── metrics/
├── decisions/
└── report/
```

Run 必须绑定：

``` text
project
dataset snapshot
teacher version
student version
pipeline config
environment
code revision
random seed
```

因此：

> **Run = Reproducibility Boundary**

------------------------------------------------------------------------

# 1.11 Run State Machine

标准状态：

``` text
CREATED
  ↓
QUEUED
  ↓
RUNNING
  ↓
WAITING_REVIEW
  ↓
REVIEWING
  ↓
WAITING_TRAINING
  ↓
TRAINING
  ↓
EVALUATING
  ↓
COMPLETED
```

异常：

``` text
FAILED
CANCELLED
ROLLED_BACK
```

Stage 必须具备：

``` text
idempotent
resumable
auditable
rollbackable
```

------------------------------------------------------------------------

# 1.12 Pipeline Stages

标准 Pipeline：

``` text
INIT
 ↓
SAMPLE
 ↓
TEACHER_ANNOTATE
 ↓
STUDENT_INFER
 ↓
CROSSCHECK
 ↓
REVIEW
 ↓
BUILD_GT
 ↓
TRAIN_STUDENT
 ↓
EVALUATE_STUDENT
 ↓
PREPARE_TEACHER_FEEDBACK
 ↓
TRAIN_TEACHER
 ↓
EVALUATE_TEACHER
 ↓
PROMOTE_TEACHER
 ↓
CONVERGENCE_CHECK
 ↓
EXPORT
```

并非每一轮必须执行全部 Stage。

例如：

``` text
Review-only Run
```

可以：

``` text
REVIEW
→ BUILD_GT
```

------------------------------------------------------------------------

# 1.13 Idempotency

每个 Stage 必须定义：

``` text
input artifact
output artifact
fingerprint
```

例如 TeacherAnnotateStage：

输入：

``` text
dataset_manifest
teacher_version
annotation_config
```

生成 fingerprint：

``` text
SHA256(inputs + config + code_version)
```

如果输出存在且 fingerprint 相同：

``` text
SKIP
```

否则：

``` text
EXECUTE
```

------------------------------------------------------------------------

# 1.14 Job Scheduler

由于当前硬件：

``` text
RTX 5060 Ti 16GB
```

且：

``` text
Teacher training
Teacher inference
YOLO training
```

不能安全并发，LocateFlow 必须提供本地 Job Queue。

状态：

``` text
QUEUED
RUNNING
SUCCEEDED
FAILED
CANCELLED
```

资源：

``` text
gpu_id
gpu_memory_requirement
cpu_requirement
ram_requirement
```

默认：

``` text
GPU concurrency = 1
```

未来可以扩展多 GPU。

------------------------------------------------------------------------

# 1.15 GPU Lock

任何 GPU workload：

``` text
Teacher inference
Teacher LoRA
YOLO training
TRT export
```

必须通过：

``` text
GPU Resource Manager
```

获取资源。

禁止 UI / Agent / shell 绕过 Scheduler 直接启动 GPU-heavy process。

------------------------------------------------------------------------

# 1.16 Teacher Registry

目录：

``` text
models/teachers/
```

例如：

``` text
LocateAnything-3B-base
LocateAnything-3B-tw-v1
LocateAnything-3B-tw-v2
```

模型状态：

``` text
CANDIDATE
VALIDATED
ACTIVE
REJECTED
ARCHIVED
```

Teacher promotion 必须通过 regression gate。

------------------------------------------------------------------------

# 1.17 Student Registry

例如：

``` text
models/students/

YOLO26s-tw-v1
YOLO26s-tw-v2
YOLO26s-tw-v3
```

每个 Student 必须记录：

``` text
dataset
training recipe
checkpoint
evaluation
export
deployment target
```

------------------------------------------------------------------------

# 1.18 Model Registry

Model Registry 必须回答：

``` text
这个模型是什么？

它从哪个 Dataset 训练？

使用什么 Recipe？

哪个 Run 生成？

指标是什么？

是否通过 Regression？

是否允许部署？
```

生命周期：

``` text
TRAINING
  ↓
CANDIDATE
  ↓
VALIDATED
  ↓
RELEASED
  ↓
ARCHIVED
```

失败：

``` text
REJECTED
```

------------------------------------------------------------------------

# 1.19 Training Recipe

训练参数必须独立持久化。

例如：

``` yaml
model: YOLO26s
dataset: elevator_tw/v3

epochs: 200
batch: 32
lr0: 0.005
freeze: 10
seed: 42

image_size: 640

environment:
  python: "3.10"
  ultralytics: "8.4.118"
```

Teacher：

``` yaml
model: LocateAnything-3B

lora:
  r: 64

attention: sdpa
max_seq_length: 1536

deepspeed:
  stage: 1
  optimizer: torch_adam
```

------------------------------------------------------------------------

# 1.20 Evaluation

Evaluation 必须区分：

``` text
Pseudo-label Agreement
```

和：

``` text
True GT Accuracy
```

禁止混用。

------------------------------------------------------------------------

# 1.21 Standard Metrics

## Teacher / Student Agreement

统计：

``` text
agree
mismatch
teacher_only
student_only
```

并额外统计：

``` text
class_confusion_rate
fragmentation_rate
matched_IoU
```

## Model Accuracy

使用人工 GT：

``` text
Precision
Recall
F1
mAP50
mAP50-95
IoU
```

## Human Review

定义：

``` text
human_correction_rate
```

建议：

``` text
number of modified/deleted/added decisions
--------------------------------------------
all reviewed object decisions
```

对于新增/删除：

-   `add` 计为 correction；
-   `delete` 计为 correction；
-   `modify` 计为 correction；
-   `accept_teacher` / `accept_student` 不计 correction；
-   `skip` 不计入 denominator。

------------------------------------------------------------------------

# 1.22 Convergence Criterion

正式收敛条件：

``` text
human_correction_rate < 5%

AND

teacher_student_agreement > 95%

AND

evaluation_window >= 500 boxes

AND

conditions hold for 2 consecutive rounds
```

推荐额外 gate：

``` text
class_confusion_rate < 1%
```

但该指标作为辅助 Gate，除非项目明确升级规范，否则不改变历史收敛定义。

最终状态：

``` text
CONVERGED
```

否则：

``` text
NOT_CONVERGED
```

------------------------------------------------------------------------

# 1.23 Independent Test Set

Independent Test Set 必须：

``` text
与训练数据无图片重叠
```

并固定：

``` text
sampling seed
```

当前：

``` text
seed = 7
images = 200
```

该数据集一旦完成 GT：

``` text
IMMUTABLE
```

后续模型只能读取，不允许训练污染。

------------------------------------------------------------------------

# 1.24 Teacher Feedback Loop

Teacher Feedback：

``` text
Human GT
   ↓
LoRA Dataset
   ↓
Teacher LoRA Training
   ↓
Teacher Candidate
   ↓
Regression Evaluation
   ↓
Promotion
```

不得：

``` text
GT
 ↓
overwrite base Teacher
```

必须创建新版本。

------------------------------------------------------------------------

# 1.25 Teacher Regression

Teacher Candidate 至少在：

``` text
original smoke set
previous validation set
independent GT
```

进行回归。

必须检测：

``` text
catastrophic forgetting
class confusion
bbox localization
output schema
latency
memory
```

只有 regression PASS：

``` text
Candidate → Validated → Active
```

------------------------------------------------------------------------

# 1.26 Export

Student Export 支持：

``` text
ONNX
TensorRT FP16
TensorRT INT8
```

未来可增加：

``` text
Jetson
NPU
other edge target
```

Export 也必须生成 Run Artifact。

例如：

``` text
exports/
└── YOLO26s-tw-v3/
    ├── model.onnx
    ├── model.engine
    ├── metadata.json
    └── benchmark.json
```

------------------------------------------------------------------------

# 1.27 Artifact Store

推荐目录：

``` text
locateflow/
├── data/
│   ├── datasets/
│   ├── manifests/
│   ├── annotations/
│   ├── reviews/
│   └── ground_truth/
│
├── models/
│   ├── teachers/
│   ├── students/
│   └── exports/
│
├── runs/
│   └── <run_id>/
│
├── reports/
│
└── index/
    └── locateflow.sqlite
```

SQLite：

> 只负责索引和查询加速。

删除 SQLite 后：

``` text
reindex
```

必须可以从 Filesystem Artifact Store 重建。

------------------------------------------------------------------------

# 1.28 Existing Scripts Migration

当前 scripts 不立即删除。

兼容层：

``` text
app/pipeline/stages/
```

通过 Adapter 调用：

``` text
scripts/annotation/annotate_yolo.py
scripts/loop/cross_check.py
scripts/elevator/make_review_artifacts.py
scripts/elevator/apply_review.py
scripts/yolo/train_yolo.sh
scripts/yolo/export_yolo.py
scripts/train/train_lora.sh
scripts/eval/eval_det.py
```

迁移原则：

``` text
Phase 1:
wrap

Phase 2:
refactor

Phase 3:
move core logic

Phase 4:
remove obsolete script
```

------------------------------------------------------------------------

# 1.29 UI Architecture

Web UI：

``` text
React
TypeScript
Vite
```

Backend：

``` text
FastAPI
Pydantic
```

UI 页面：

``` text
/
├── Dashboard
├── Projects
│   └── Project Detail
├── Datasets
│   └── Dataset Detail
├── Runs
│   └── Run Detail
├── Review
├── Training
├── Models
├── Evaluation
├── Reports
└── Settings
```

------------------------------------------------------------------------

# 1.30 Review UI Requirements

必须支持：

``` text
image zoom
bbox overlay
Teacher layer
YOLO layer
GT layer
next/previous
keyboard shortcuts
accept teacher
accept YOLO
modify
delete
add
merge
split
empty image
skip
```

自动标记：

``` text
class mismatch
teacher only
student only
fragmentation
low IoU
```

------------------------------------------------------------------------

# 1.31 Run Console

Run 页面必须展示：

``` text
Run ID
Dataset
Teacher
Student
Current Stage
State
Progress
GPU
Memory
Logs
Artifacts
Metrics
Report
```

支持：

``` text
Start
Pause
Resume
Retry
Cancel
Rollback
Open Artifact
```

------------------------------------------------------------------------

# 1.32 API

第一版 API：

``` text
POST /api/projects
GET  /api/projects

POST /api/datasets
GET  /api/datasets
GET  /api/datasets/{id}

POST /api/runs
GET  /api/runs
GET  /api/runs/{id}

POST /api/runs/{id}/start
POST /api/runs/{id}/pause
POST /api/runs/{id}/resume
POST /api/runs/{id}/cancel
POST /api/runs/{id}/retry
POST /api/runs/{id}/rollback

GET  /api/reviews/{run_id}
POST /api/reviews/{run_id}/decision

POST /api/training/student
POST /api/training/teacher

GET  /api/models
GET  /api/models/{id}
POST /api/models/{id}/promote
POST /api/models/{id}/rollback

GET /api/evaluations/{run_id}
GET /api/reports/{run_id}
```

API 必须保持：

``` text
idempotent where applicable
```

------------------------------------------------------------------------

# 1.33 CLI

CLI：

``` bash
locateflow project list

locateflow dataset list

locateflow run create --project elevator_two_wheel

locateflow run start tw_iter_0004

locateflow run status tw_iter_0004

locateflow review open tw_iter_0004

locateflow train student tw_iter_0004

locateflow train teacher tw_iter_0004

locateflow eval tw_iter_0004

locateflow model list

locateflow model promote <model_id>
```

CLI 与 UI 使用相同 API。

------------------------------------------------------------------------

# 1.34 Agent Skill

`skills/annotation-yolo-loop/SKILL.md` 最终定位：

``` text
Agent Integration Adapter
```

Agent 不直接执行：

``` text
python scripts/...
bash ...
```

而是：

``` text
create_run
start_run
get_run_status
get_review_queue
submit_review
start_training
get_metrics
promote_model
```

Agent 永远不拥有：

``` text
source of truth
run state
model registry
```

------------------------------------------------------------------------

# 1.35 Reports

平台自动生成：

``` text
reports/progress_report.md
reports/result_report.md
reports/INDEX.md
```

报告数据来自：

``` text
Run
Metric
Dataset
Model
Decision
```

而不是人工复制粘贴。

------------------------------------------------------------------------

# 1.36 progress_report.md

用于回答：

``` text
项目做到哪里？

最近发生了什么？

当前 Run 是什么？

有什么阻塞？

下一步是什么？
```

------------------------------------------------------------------------

# 1.37 result_report.md

用于回答：

``` text
实验到底证明了什么？

数据是什么？

模型是什么？

指标是什么？

结论是什么？

限制是什么？
```

禁止将：

``` text
progress
```

和：

``` text
scientific result
```

混为一谈。

------------------------------------------------------------------------

# 1.38 reports/INDEX.md

自动维护：

``` text
Report ID
Run ID
Date
Dataset
Model
Purpose
Conclusion
Status
```

历史报告：

``` text
reports/01-15
```

保持兼容。

------------------------------------------------------------------------

# 1.39 Naming Convention

新实体统一：

``` text
<domain>_<purpose>_<version>
```

例如：

``` text
elevator_tw_v1
elevator_tw_independent_test_v1

locateanything_tw_v1
yolo26s_tw_v3

tw_iter_0004
```

版本：

``` text
v1
v2
v3
```

实验 Run：

``` text
iter_0001
iter_0002
```

禁止：

``` text
final
final2
latest
new
new2
test
test_new
```

------------------------------------------------------------------------

# 1.40 Code Layout

最终目标：

``` text
locateflow/
├── app/
│   ├── core/
│   ├── storage/
│   ├── pipeline/
│   ├── execution/
│   └── api/
│
├── web/
│   └── frontend/
│
├── scripts/
│   ├── annotation/
│   ├── elevator/
│   ├── loop/
│   ├── yolo/
│   ├── train/
│   ├── eval/
│   └── infer/
│
├── skills/
│   └── annotation-yolo-loop/
│
├── configs/
├── data/
├── models/
├── runs/
├── reports/
├── tests/
│
├── pyproject.toml
└── run_platform.sh
```

------------------------------------------------------------------------

# 2. Engineering Constraints

## 2.1 Runtime

``` text
Windows 11
WSL2
Ubuntu 22.04
Python 3.10+
```

Windows：

``` text
Web Browser
Human Review
Platform Launcher
```

WSL：

``` text
Teacher
YOLO
Training
Inference
Evaluation
Export
```

------------------------------------------------------------------------

# 2.2 Environments

Teacher：

``` text
locate_anything_sft
```

主要：

``` text
Python 3.10
Torch 2.9.0+cu130
Transformers 4.57.1
DeepSpeed 0.15.4
```

Student：

``` text
yolo
```

主要：

``` text
Ultralytics >= 8.4
YOLO26
```

平台自身环境：

``` text
locateflow
```

原则：

> Platform dependency 与 Model Runtime dependency 分离。

LocateFlow 不应该把：

``` text
torch
transformers
ultralytics
```

直接作为自身核心 dependency。

------------------------------------------------------------------------

# 2.3 GPU Constraint

当前：

``` text
RTX 5060 Ti 16GB
```

硬约束：

``` text
Teacher Training
Teacher Inference
```

不得默认并发。

Teacher LoRA：

``` text
r=64
sdpa
seq<=2048
DeepSpeed ZeRO-1
torch_adam
```

当前推荐：

``` text
MAX_SEQ=1536
```

除非实验明确要求 2048。

------------------------------------------------------------------------

# 2.4 No Heavy Infrastructure

第一版禁止引入：

``` text
Kubernetes
Airflow
Ray
Kafka
Redis
Celery
PostgreSQL
microservice architecture
```

原因：

当前工作负载：

``` text
single workstation
single GPU
local user
long-running jobs
filesystem datasets
```

复杂度收益比不成立。

------------------------------------------------------------------------

# 3. Data Governance

## 3.1 Source Hierarchy

可信度：

``` text
Human GT
   >
Teacher / Student predictions
   >
Heuristic pseudo labels
```

------------------------------------------------------------------------

# 3.2 Immutable Artifacts

以下一旦完成不得原地修改：

``` text
Dataset Version
Independent Test Set
Ground Truth Version
Model Version
Run
Evaluation Result
Export Artifact
```

修改必须创建新版本。

------------------------------------------------------------------------

# 3.3 Checksum

关键 Artifact 记录：

``` text
SHA256
```

包括：

``` text
dataset manifest
model checkpoint
recipe
review decision
evaluation result
export artifact
```

------------------------------------------------------------------------

# 3.4 Auditability

任意模型必须可以反查：

``` text
Model
 ↓
Run
 ↓
Training Recipe
 ↓
Dataset Version
 ↓
GT
 ↓
Review Decisions
 ↓
Original Images
```

任意 GT 必须可以反查：

``` text
GT
 ↓
Human Decision
 ↓
Teacher / Student Candidate
 ↓
Original Annotation
```

------------------------------------------------------------------------

# 4. Security / Safety

当前为 local single-user platform。

第一版：

``` text
localhost only
```

默认：

``` text
127.0.0.1
```

不得默认监听：

``` text
0.0.0.0
```

因为平台可以执行：

``` text
shell
python
GPU workloads
filesystem operations
```

远程暴露必须作为未来明确的安全项目单独处理。

------------------------------------------------------------------------

# 5. Rollback

## 5.1 Run Rollback

Run 失败：

``` text
FAILED
```

允许：

``` text
retry
```

如果 Artifact 已污染：

``` text
rollback
```

恢复到最近稳定 Artifact。

------------------------------------------------------------------------

# 5.2 Model Rollback

Model：

``` text
ACTIVE
```

退回：

``` text
previous VALIDATED
```

禁止删除历史模型。

------------------------------------------------------------------------

# 5.3 Dataset Rollback

Dataset Version immutable。

错误数据：

``` text
v3
```

不能：

``` text
overwrite v3
```

必须：

``` text
v4
```

------------------------------------------------------------------------

# 6. Testing Strategy

## 6.1 Unit Tests

覆盖：

``` text
Manifest
State Machine
Decision
Metric
Version
Artifact
Convergence
```

------------------------------------------------------------------------

## 6.2 Integration Tests

至少：

``` text
Dataset
→ Teacher
→ Crosscheck
→ Review
→ GT
```

------------------------------------------------------------------------

## 6.3 End-to-End Test

固定 tiny fixture：

``` text
10 images
```

执行：

``` text
iterate
```

要求：

``` text
所有 Stage 完成
Run COMPLETED
Artifacts 完整
Metrics 可生成
Report 可生成
```

------------------------------------------------------------------------

## 6.4 Regression Test

必须保留当前历史基准：

``` text
YOLO26s v3
mAP50 ≈ 0.995
mAP50-95 ≈ 0.954
```

平台重构不得破坏历史实验复现能力。

------------------------------------------------------------------------

# 7. Implementation Roadmap

## Phase P0 --- Platform Skeleton

产物：

``` text
app/
web/
storage/
FastAPI
React
SQLite
launcher
```

验收：

``` text
localhost:8767
```

可访问。

------------------------------------------------------------------------

## Phase P1 --- Run Engine

产物：

``` text
Run
State Machine
Job Scheduler
GPU Lock
Artifact Manager
```

验收：

``` text
sample
→ teacher
→ crosscheck
```

一键运行。

------------------------------------------------------------------------

## Phase P2 --- Review Platform

产物：

``` text
Review UI
Decision API
Conflict Detection
Fragment Detection
GT Builder
```

验收：

当前：

``` text
200 images
343 teacher boxes
```

可完整人工审核。

------------------------------------------------------------------------

## Phase P3 --- Student Training

产物：

``` text
YOLO Training Stage
Evaluation Stage
Model Registry
```

验收：

平台复现：

``` text
YOLO26s v3
mAP50 ≈ 0.995
mAP50-95 ≈ 0.954
```

------------------------------------------------------------------------

## Phase P4 --- Teacher Feedback

产物：

``` text
Teacher Feedback Stage
LoRA Training
Teacher Registry
Regression Gate
Promotion
```

验收：

``` text
teacher_tw_v1
```

可以独立注册、评估、promote/rollback。

------------------------------------------------------------------------

## Phase P5 --- Convergence Engine

产物：

``` text
Convergence Calculator
Quality Dashboard
Automatic Report
```

验收：

自动判定：

``` text
CONVERGED
```

------------------------------------------------------------------------

## Phase P6 --- Agent Integration

产物：

``` text
skills/annotation-yolo-loop/SKILL.md
```

Agent 通过 API 控制平台。

验收：

Agent 不直接修改 Artifact。

------------------------------------------------------------------------

## Phase P7 --- Production Baseline

最终产物：

``` text
LocateFlow Annotation Platform v1.0
```

必须具备：

``` text
✓ Web UI
✓ Dataset management
✓ Run management
✓ Human review
✓ GT governance
✓ YOLO training
✓ Teacher LoRA feedback
✓ Model registry
✓ Evaluation
✓ Convergence
✓ Reports
✓ CLI
✓ Agent API
✓ Resume
✓ Idempotency
✓ Rollback
✓ Audit trail
```

------------------------------------------------------------------------

# 8. Current Migration Plan

当前已有：

``` text
scripts/annotation/
scripts/elevator/
scripts/loop/
scripts/yolo/
scripts/train/
scripts/eval/
scripts/infer/
```

全部保留。

第一阶段建立：

``` text
app/pipeline/stages/
```

Adapter：

``` text
TeacherAnnotateStage
CrossCheckStage
ReviewStage
BuildGTStage
YOLOTrainStage
EvaluateStage
TeacherFeedbackStage
TeacherTrainStage
ExportStage
```

不要立即重写底层算法。

------------------------------------------------------------------------

# 9. Immediate Next Task

当前独立测试集：

``` text
200 images
```

仍然是最高优先级的真实数据闭环。

首先：

``` text
200 图人工复核
```

重点：

``` text
class mismatch
teacher_only
yolo_only
fragmentation
```

然后：

``` text
Independent GT
 ↓
Evaluate YOLO v3
 ↓
Evaluate Teacher
 ↓
Teacher feedback dataset
 ↓
Teacher LoRA v1
```

该过程同时作为：

> **LocateFlow P0/P1/P2 的真实业务验收数据。**

不要为了开发平台而制造 dummy
workflow；直接用当前真实两轮车闭环作为第一条 Golden Workflow。

------------------------------------------------------------------------

# 10. Architecture Acceptance Criteria

LocateFlow 架构正式完成的必要条件：

### A. User Experience

普通用户不使用 Agent：

``` text
打开网页
→ 创建 Run
→ 审核
→ 训练
→ 查看结果
```

即可完成一轮闭环。

### B. Reproducibility

任意 Model：

``` text
Model → Run → Dataset → GT → Recipe
```

全部可追溯。

### C. Reliability

浏览器关闭：

``` text
Run 不丢失
```

进程失败：

``` text
Run 可 Resume / Retry
```

Stage 重复执行：

``` text
不会重复污染 Artifact
```

### D. Governance

人工修改：

``` text
全部可审计
```

模型：

``` text
不可覆盖历史版本
```

Dataset：

``` text
不可覆盖历史版本
```

### E. Agent Independence

Agent 完全退出：

``` text
Platform 仍可独立工作
```

Agent 再启动：

``` text
可以读取 Platform State
```

### F. Historical Compatibility

现有：

``` text
reports/01-15
scripts/*
```

历史结果保持可追溯。

------------------------------------------------------------------------

# 11. Final Architectural Position

LocateFlow 最终不是：

``` text
LocateAnything
      +
YOLO
      +
Reviewer
      +
Agent Skill
```

而是：

``` text
                LocateFlow
                    │
        ┌───────────┴───────────┐
        │                       │
   Control Plane          Execution Engine
        │                       │
        ├── Project             ├── Teacher
        ├── Dataset             ├── Student
        ├── Review              ├── Training
        ├── Run                 ├── Evaluation
        ├── Model               └── Export
        ├── Metric
        └── Report
                    │
             Artifact Store
                    │
             Immutable History
```

其核心抽象不是：

``` text
"执行一个脚本"
```

而是：

``` text
"推进一个可审计的 Dataset/Model Run"
```

其核心反馈不是：

``` text
Teacher → YOLO
```

而是：

``` text
Prediction
   ↓
Disagreement
   ↓
Human Decision
   ↓
Ground Truth
   ↓
Student Improvement
   ↓
Teacher Improvement
   ↓
Prediction
```

因此：

> **LocateFlow 的真正产品形态是一个 Human-in-the-loop Visual Data
> Flywheel Platform。**

Agent 是操作员之一；Web UI 是普通用户入口；CLI 是工程师入口；Pipeline
Engine 才是系统核心；Dataset / Run / GT / Model / Metric / Artifact
才是系统真正需要长期维护的资产。
