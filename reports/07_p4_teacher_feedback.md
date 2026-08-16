# 07 Phase P4 —— Teacher Feedback（教师 LoRA 反哺 / 注册 / 回归门禁）

- 日期：2026-08-16
- 承接：报告 06（P3 Student Training）
- 定位：PROJECT.md §7 P4；把研究期 LoRA 预研与反哺管线接入平台，形成"更准教师 → 更少人工修正"的飞轮
- 状态：in-progress（2026-08-17 核心达成：Feedback/Train Stage + Teacher Registry + Regression Gate；真实 LoRA-vs-base 回归评估待跑）

---

## 0. 结论（TL;DR）

1. P4 目标：Teacher Feedback Stage + LoRA Training + Teacher Registry + Regression Gate + Promotion，验收 = **teacher_tw_v1 可独立注册、评估、promote/rollback**。
2. 反馈链：Human GT → LoRA Dataset → Teacher LoRA Training → Teacher Candidate → Regression Evaluation → Promotion；**不得用 GT 覆盖 base Teacher，必须创建新版本**（§1.24）。
3. 研究侧已验证 16GB 单卡 LoRA 可行（r=64 + sdpa + seq≤2048 + DS ZeRO-1 torch_adam），反哺管线 run_teacher_feedback_prep.sh 已工具化，等 GT 累积后执行。

---

## 1. 目标

让平台内 Run 能驱动"人工 GT → 教师微调 → 候选评估 → 发布"，并维护 Teacher Registry 生命周期。

## 2. 产物（PROJECT.md §7 P4）

- TeacherFeedbackStage：GT → LoRA 数据集（JSONL + recipe）
- TeacherTrainStage：包装 `scripts/train/train_lora.sh`
- Teacher Registry：`models/teachers/`，状态 CANDIDATE/VALIDATED/ACTIVE/REJECTED/ARCHIVED
- Regression Gate：候选至少在 original smoke set / previous validation set / independent GT 上回归（§1.25）
- Promotion / Rollback：Candidate → Validated → Active；ACTIVE → previous VALIDATED

## 3. 验收标准

- `teacher_tw_v1` 可独立注册、评估、promote/rollback；
- Teacher Recipe 持久化（LoRA r=64 / attention sdpa / max_seq_length 1536 / DS stage 1 torch_adam，§1.19）。

## 4. 设计要点

- Teacher 版本命名：`LocateAnything-3B-base`、`LocateAnything-3B-tw-v1`、`-tw-v2`（§1.16）。
- Regression 必须检测：catastrophic forgetting / class confusion / bbox localization / output schema / latency / memory（§1.25）。
- 16GB 显存约束：Teacher 训练与推理不可并发；MAX_SEQ 默认 1536（§2.3），除非实验明确要求 2048。
- 反哺数据口径：坐标 [0,1000]（run_teacher_feedback_prep.sh 输出格式，reports/15 §3）。

## 5. 研究侧事实（LoRA 基线）

- 报告 05：LoRA/SFT 预研——16GB 单卡方案 = LoRA r64 + sdpa + seq≤2048 + DS ZeRO-1(torch_adam)；全参 SFT 不可行；定位 DeepSpeed 0.15.4 Blackwell sm_120 JIT 编译 bug（compute_1.）需 torch_adam 绕行。
- 报告 06：小批量验证——78 伪标签样本 150 步 loss 1.19→0.41，holdout 8/8 类别一致、IoU 0.987（自洽口径，偏乐观）；3 个 16GB 问题（高帧丢弃/model_max_length 烤死/fast-hybrid 大图回归）及 launcher 改进。
- 报告 15：反哺管线工具化——`run_teacher_feedback_prep.sh [gt_dir] [out_dir]`：输入人工 GT 目录（当前 elevator_sample_tw_gt 81 框），输出 manifest_hgt.jsonl + train.jsonl/val.jsonl/recipe.json；微调命令 `train_lora.sh --meta recipe.json --output ~/data/lora_gas/teacher_tw_v1 --steps 150 --seq 1792`。
- 教师当前基线（报告 13）：两轮车人工 GT 上 F1 0.751（P 0.621 / R 0.951）——提升空间主要在精度（误检 + 类别翻转）。

## 6. 风险与权衡

1. 反哺数据量门槛：GT 至少达到数百框级才有微调意义（当前 81 框偏少），P4 应与 P2 的 200 图复核（~350 框）联动，GT 量起来后再跑 teacher_tw_v1。
2. 灾难性遗忘是教师微调头号风险：Regression Gate 必须包含 smoke/历史 val/独立 GT 三路，不能只看新域指标。
3. 教师推理本身是性能瓶颈（~2s/图 VLM），反哺后教师作为"标注引擎"的吞吐需单独评估（可后续 YOLO 预筛 + 教师精修，reports/10 §7.4）。

## 7. 下一步（进入 P5 前）

- [ ] TeacherFeedbackStage / TeacherTrainStage Adapter
- [ ] Teacher Registry + Regression Gate
- [ ] 200 图独立 GT 完成后并入反哺输入，训练 teacher_tw_v1
- [ ] 用反哺教师做下一轮 2K 标注修正（→ v4，reports/15 §4）

## 8. 关联

- PROJECT.md：§1.16、§1.19、§1.24–1.25、§2.3、§7 P4
- 研究报告：locate_anything reports/05、06、13、15
---

## 9. 平台 P4 进度（2026-08-17）

- ✅ TeacherFeedbackStage：GT → LoRA 数据集（yolo_txt_to_manifest + build_train_jsonl 适配器；recipe 路径按后端归一化）；iter_0008 在 tw_hgt（320 图/293 框）上产出 train 234 / val 12 / recipe
- ✅ TeacherTrainStage：train_lora.sh 适配器（bash，WSL locate_anything_sft + deepSpeed；MODEL_PATH 指向 ~/data/models/LocateAnything-3B）；iter_0009 微训练 3 steps 成功（loss 1.5618），产出全量 LoRA checkpoint（2 分片 + checkpoint-3 + done.txt）
- ✅ Teacher Registry：ModelService kind=teacher（models/teachers/，不可变 + history）；API register/promote/rollback
- ✅ Regression Gate（§1.25）：teacher 提升到 VALIDATED+ 必须记录 PASSED regression；门禁实测：未记录→阻断，记录后→放行；rollback 仅限 ACTIVE→previous VALIDATED
- ✅ 生命周期验证：locateanything_tw_v1 CANDIDATE→VALIDATED→RELEASED→ACTIVE→回滚 VALIDATED（history 完整）
- ✅ 测试 55 passed
- ✅ 真实回归评估（2026-08-17，20 图/17 GT 框，eval_teacher_gt.py）：
  | 模型 | P | R | F1 |
  |---|---|---|---|
  | base（LocateAnything） | 0.593 | 0.941 | **0.7273** |
  | LoRA（3 steps 冒烟） | 0.485 | 0.941 | **0.6400** |
  - 结论：3-step LoRA **未通过回归门禁**（F1 delta -0.087 > 容差 0.05）→ locateanything_tw_v1 记录 regression passed=False 并置 **REJECTED**（科学诚实：冒烟 LoRA 未改善，需正式 150 steps + 更多 GT）
- 新增：POST /api/models/{id}/reject（REJECTED 状态）；scripts/eval/eval_teacher_gt.py（教师预测 vs GT 评估，P4/P7 复用）
- 已修复：train_lora.sh 尾部 tokenizer 恢复段 MAX_SEQ 未传入 python 的 bug（工程仓库副本）