# 04 Phase P1 —— Run Engine（Run / 状态机 / 调度 / GPU Lock）

- 日期：2026-08-16
- 承接：报告 03（P0 骨架）
- 定位：PROJECT.md §7 P1；执行层落地，跑通"一键 Run"
- 状态：in-progress（2026-08-16 核心引擎落地并真实端到端验证；REVIEW/BUILD_GT 等后续阶段随 P2/P3 接入）

---

## 0. 结论（TL;DR）

1. P1 目标：实现 Run / State Machine / Job Scheduler / GPU Lock / Artifact Manager，验收 = **sample → teacher → crosscheck 一键运行**。
2. Run 是核心抽象：`Run = Reproducibility Boundary`，绑定 dataset snapshot / teacher version / student version / config / environment / code revision / seed。
3. 研究期脚本（annotate_yolo.py、cross_check.py 等）通过 Adapter 包装进 Pipeline Stages，**不推倒重写**（§1.28）。

---

## 1. 目标

把 Execution Engine（报告 01 §4）落地：State Machine、Job Scheduler、GPU Lock、Artifact Manager，让一个真实 Run 能从 INIT 走到 CROSSCHECK。

## 2. 产物（PROJECT.md §7 P1）

- Run 模型与 `runs/<run_id>/` 目录规范（run.json / config.yaml / state.json / logs/ / artifacts/ / metrics/ / decisions/ / report/）
- 状态机：CREATED→QUEUED→RUNNING→WAITING_REVIEW→…→COMPLETED；异常 FAILED/CANCELLED/ROLLED_BACK
- Job Scheduler：QUEUED/RUNNING/SUCCEEDED/FAILED/CANCELLED；GPU concurrency=1
- GPU Resource Manager（GPU Lock）：所有 GPU workload 强制获取资源
- Stage Adapter 框架：`app/pipeline/stages/` 首批含 TeacherAnnotateStage / CrossCheckStage（§8 迁移计划）
- Idempotency 机制：Stage fingerprint = SHA256(inputs+config+code_version)，命中即 SKIP

## 3. 验收标准

- 对真实 200 图独立测试集（或首轮 120 图）执行 `sample → teacher → crosscheck` 一键 Run，产出完整 artifacts + metrics + report 骨架；
- 浏览器关闭 / 进程失败后 Run 不丢，可 Resume / Retry；重复执行不重复污染 Artifact（§10-C）。

## 4. 设计要点

- Pipeline 标准阶段（§1.12）：INIT/SAMPLE/TEACHER_ANNOTATE/STUDENT_INFER/CROSSCHECK/…/EXPORT，非每轮全跑（如 Review-only Run = REVIEW→BUILD_GT）。
- Adapter 清单（PROJECT.md §8）：TeacherAnnotateStage、CrossCheckStage、ReviewStage、BuildGTStage、YOLOTrainStage、EvaluateStage、TeacherFeedbackStage、TeacherTrainStage、ExportStage。
- 被包装的研究脚本：`scripts/annotation/annotate_yolo.py`、`scripts/loop/cross_check.py`、`scripts/elevator/make_review_artifacts.py`、`scripts/elevator/apply_review.py`、`scripts/yolo/train_yolo.sh`、`scripts/yolo/export_yolo.py`、`scripts/train/train_lora.sh`、`scripts/eval/eval_det.py`。
- 迁移四阶段原则：wrap → refactor → move core logic → remove obsolete script。

## 5. 研究侧事实（Adapter 输入基线）

- 教师标注：annotate_yolo.py 已在 1998 图上产出 3231 框（reports/14）、200 图上 343 框（reports/15）；速度 ~1–2s/图（VLM 瓶颈）。
- 交叉校验：cross_check.py 已产出 best-IoU 分歧分析（reports/12：一致率 5.6%；reports/15：55.2%），含 agree/mismatch/teacher_only/yolo_only 统计口径。
- 采样：sample_dataset.py 支持分层采样 + `--exclude-file`（防泄漏，reports/14/15）。
- 已知待修：cross_check.py 需同类碎片合并（reports/13 Case 1），annotate_yolo.py 需同目标跨类冲突标记（reports/13 Case 2）——这些应作为 Stage 内子任务纳入 P1。

## 6. 风险与权衡

1. 状态机过细会增加复杂度，但 Run 可复现/可恢复是平台立身之本；P1 先覆盖主路径状态，异常态逐步补齐。
2. Adapter 包装 vs 重写的取舍：先 wrap 保证历史结果可复现（回归基准 v3 mAP50≈0.995 不能破坏，§6.4），再逐段 refactor。
3. GPU 串行：P1 的 Scheduler 必须真实持有锁（进程级 lockfile + 显存申请记录），不能只在 UI 层"假装"排队，否则复现研究期 OOM 教训（reports/06）。

## 7. 下一步（进入 P2 前）

- [ ] Run 状态机 + 幂等单测（§6.1 覆盖 Manifest/State Machine/Artifact）
- [ ] TeacherAnnotateStage / CrossCheckStage Adapter 跑通一键 Run
- [ ] GPU Lock 与 Job Scheduler 落地
- [ ] 用真实两轮车数据做端到端验收（200 图，避免 dummy）

## 8. 关联

- PROJECT.md：§1.10–1.15、§1.28、§6、§7 P1、§8、§9
- 研究报告：locate_anything reports/12、13、14、15（cross_check / 采样 / 分歧统计）
---

## 9. 当前进度（2026-08-16）

- ✅ Job Scheduler + GPU Lock：`app/execution/scheduler.py`（文件锁 index/gpu.lock，跨 Windows↔WSL 边界权威；GPU concurrency=1）
- ✅ Stage 基座：`app/pipeline/stages/base.py`（fingerprint=SHA256(inputs+config)，幂等 SKIP）；SampleStage / TeacherAnnotateStage / CrossCheckStage（Adapter 包装研究脚本，经 Runtime 分派 WSL，回退 Windows conda）
- ✅ Run 持久化：runs/<id>/{run.json,state.json,artifacts/}；状态机接线（CREATED→QUEUED→RUNNING→COMPLETED/FAILED）
- ✅ Control Plane API：POST /api/runs、POST /api/runs/{id}/start、GET /api/runs(/{id})
- ✅ 真实端到端验证（iter_0001，10 图切片）：SAMPLE→TEACHER_ANNOTATE（WSL locate_anything_sft，~27s）→CROSSCHECK（WSL yolo v3）→ **COMPLETED**；重跑时 SAMPLE 幂等 SKIPPED
  - crosscheck 真实产物：10 图 / 教师 15 框 / YOLO 14 框；agree 7 / class_mismatch 4 / teacher_only 4 / yolo_only 3
- ✅ 测试 38 passed（scheduler/stages/run_service/api_runs）
- ⏳ 待接阶段：REVIEW/BUILD_GT（P2）、YOLOTrain/Evaluate（P3）、TeacherFeedback（P4）
- 已知修复：WSL 子进程输出按 utf-8 解码（Windows gbk 默认解码会崩）；教师模型默认路径 ~/data/models/LocateAnything-3B
---

## 10. 阶段衔接（2026-08-17）

- REVIEW/BUILD_GT 阶段已在 P2 落地（reports/05）；Run 状态机支持 REVIEW 后 WAITING_REVIEW 暂停与续跑
- P1 验收（sample→teacher→crosscheck 一键运行）持续有效：iter_0001/0002/0003 均经同一引擎驱动