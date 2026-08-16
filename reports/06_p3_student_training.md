# 06 Phase P3 —— Student Training（YOLO 训练 / 评估 / 模型注册）

- 日期：2026-08-16
- 承接：报告 05（P2 Review Platform）
- 定位：PROJECT.md §7 P3；把研究期 YOLO 训推框架接入平台
- 状态：in-progress（2026-08-17 核心落地：YOLOTrain/Evaluate Stage + Student Registry；全量复现 v3 训练待长任务）

---

## 0. 结论（TL;DR）

1. P3 目标：YOLO Training Stage + Evaluation Stage + Student Registry，验收 = **平台复现 v3：mAP50 ≈ 0.995 / mAP50-95 ≈ 0.954**（人工 GT val 口径）。
2. Evaluation 必须区分 Pseudo-label Agreement 与 True GT Accuracy，禁止混用（§1.20）。
3. Student Registry 记录 dataset / recipe / checkpoint / evaluation / export / deployment target，模型不可覆盖历史版本。

---

## 1. 目标

让平台内 Run 能驱动 YOLO26s 训练与评估，产出与历史 v3 可复现对比的指标，并把模型注册进 Student Registry。

## 2. 产物（PROJECT.md §7 P3）

- YOLOTrainStage：包装 `scripts/yolo/train_yolo.sh`，Training Recipe 独立持久化（§1.19）
- EvaluateStage：包装 `scripts/eval/eval_det.py`，标准化 P/R/F1/mAP50/mAP50-95/IoU
- Student Registry：`models/students/`，状态 TRAINING/CANDIDATE/VALIDATED/RELEASED/ARCHIVED/REJECTED
- 训练 Run 的可复现链路：Run → Dataset → GT → Recipe → Checkpoint → Metrics → Export

## 3. 验收标准

- 平台内一键触发训练，复现 `YOLO26s-tw-v3`：val mAP50 ≈ 0.995 / mAP50-95 ≈ 0.954（同人工 GT val 12 图口径）；
- 独立测试 GT（报告 15 完成人工复核后）可对 v3 做真值评估；
- 模型注册/版本不可变/回滚（ACTIVE → previous VALIDATED）。

## 4. 设计要点

- Recipe 示例（§1.19）：

```yaml
model: YOLO26s
dataset: elevator_tw/v3
epochs: 200
batch: 32
lr0: 0.005
freeze: 10
seed: 42
image_size: 640
environment: { python: "3.10", ultralytics: "8.4.118" }
```

- 评估口径（§1.21）：Model Accuracy 用人工 GT 的 Precision/Recall/F1/mAP50/mAP50-95/IoU；Agreement 单独统计 agree/mismatch/teacher_only/student_only + class_confusion_rate + fragmentation_rate + matched_IoU。
- 回归约束（§6.4）：平台重构不得破坏历史实验复现能力，v3 为基准。
- Export 也生成 Run Artifact：`exports/YOLO26s-tw-v3/{model.onnx, model.engine, metadata.json, benchmark.json}`（§1.26）。

## 5. 研究侧事实（训练基线）

- 报告 14：v3 = batch32/lr0.005/freeze10/best@49（early-stop@99），数据 2106 训练图（1998 伪标签 + 108 人工 GT）→ 人工 GT val mAP50 0.995 / mAP50-95 0.954 / P 0.924 / R 0.979；v1 0.757 / v2 0.504（数据量不足）。
- 报告 09：YOLO26s 训练 ~6.4 min/200 epochs，峰值显存 ~5.6GB；导出 ONNX 14s、TRT FP16 ~300s / 4.1ms/帧@640（较 PT 17.4ms 快 ~4×）；FP16 低置信框（<~0.3）有边界差异，需工程阈值确认。
- 已知教训：val 12 图 / 9 实例偏小（报告 14 §4），独立测试 200 图是更可靠的泛化口径；scooter P 0.924 的边界需更多数据（报告 09 §6）。

## 6. 风险与权衡

1. 伪标签训练 vs 人工 GT 训练：研究证明"大伪标签集 + 少量人工 GT"优于"小人工 GT 集"（v3 vs v2），P3 的 Recipe 应显式记录 GT 来源与比例，避免复现漂移。
2. 训练 reproducibility：seed、cache、workers 等必须入 Recipe；Ultralytics 版本锁定 8.4.118。
3. 评估自洽陷阱：Pseudo-label 上评估会虚高（报告 07 F1≈1.0 教训），P3 默认评估入口必须选 GT 口径。

## 7. 下一步（进入 P4 前）

- [ ] YOLOTrainStage / EvaluateStage Adapter 跑通
- [ ] Student Registry + Recipe 持久化
- [ ] 用独立测试 GT 评估 v3（与 12 图 val 交叉验证，报告 15 §4）
- [ ] 复现基准 v3 验收通过后冻结基线

## 8. 关联

- PROJECT.md：§1.17–1.21、§1.26、§6、§7 P3
- 研究报告：locate_anything reports/09、13、14、15
---

## 9. 独立测试评估（2026-08-16：200 图人工 GT，IoU≥0.5 同类匹配，碎片合并）

| 模型 | TP | FP | FN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 教师（LA 原始 344 提案） | 196 | 148 | 13 | 0.570 | 0.938 | 0.709 |
| YOLO v3（tw_run_v3，合并后） | 182 | 84 | 27 | 0.684 | 0.871 | 0.766 |

- GT=209 框（scooter 122 / bicycle 87；另 3 漏检框未计入 eval_review 口径）
- YOLO 碎片：raw 279 → merged 266（13 组合并，~4.7%）
- 结论：**v3 在 200 图独立人工 GT 上首次超越教师**（F1 0.766 vs 0.709）——扩数据+调优使学生成为该域更强的检测器；教师优势在高召回（标注提案引擎），劣势在精度（误检+类别混淆）
- 该结果同时是 P3 平台"复现 v3"验收的独立真值口径（12 图 val 之外）
---

## 10. 平台 P3 进度（2026-08-17）

- ✅ YOLOTrainStage：`scripts/yolo/train_yolo_generic.py`（recipe 驱动）+ Runtime 分派 WSL yolo env；GPU Lock 由调度器持有
- ✅ EvaluateStage：`scripts/yolo/val_yolo.py` → metrics JSON（mAP50/mAP50-95/P/R）
- ✅ Student Registry：`app/core/model_service.py` + API（POST/GET /api/models、promote/rollback）；models/students/ 不可变版本 + history
- ✅ 回归验证：平台内 EvaluateStage 评估 v3 → **mAP50 0.995 / mAP50-95 0.9537 / P 0.9239 / R 0.9793**（与 PROJECT.md §0.4 / reports/14 一致，§6.4 回归基准达成）
- ✅ 训练链路验证：iter_0006 YOLO_TRAIN（tw2k 真实数据，2 epochs@imgsz320）→ best.pt → iter_0007 EVALUATE（mAP50 0.7026，欠训练符合预期）
- ✅ 注册：yolo26s_tw_v3（VALIDATED）、yolo26s_tw_v4_candidate（CANDIDATE）
- ⏳ 全量复现：平台内 200 epochs @ 2K 数据长训练（~30-60min）作为后续任务
- 已知修复：训练权重默认路径改为仓库内 yolo26s.pt（避免 WSL 下载卡住）；EVALUATE model 路径按后端翻译