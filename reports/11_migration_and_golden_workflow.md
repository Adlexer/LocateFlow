# 11 迁移计划与 Golden Workflow（立即任务）

- 日期：2026-08-16
- 承接：报告 00–10（阶段基线）
- 定位：PROJECT.md §8 迁移计划 + §9 立即任务；工程落地的"第一条真实闭环"
- 状态：in-progress（200 图复核已完成；独立 GT + 评估 + 教师反哺数据已生成；教师 LoRA v1 训练待本地 conda 环境 deepspeed 评估后执行）

---

## 0. 结论（TL;DR）

1. **立即任务 = 200 图人工复核**（最高优先级真实数据闭环）：复核工件已就绪（reviewer.html，http://127.0.0.1:8767），产出独立测试 GT → 评估 v3 → 评估教师 → 教师反哺数据集 → teacher LoRA v1。
2. **迁移原则**：现有 scripts 全部保留，第一阶段建立 `app/pipeline/stages/` 用 Adapter 包装；迁移四阶段 wrap → refactor → move → remove。
3. **Golden Workflow**：不用 dummy 数据验证平台；直接用真实两轮车闭环作为 P0/P1/P2 的业务验收数据。

---

## 1. 迁移计划（PROJECT.md §8）

### 1.1 现状资产（保留）
研究期脚本目录：`scripts/annotation/`、`scripts/elevator/`、`scripts/loop/`、`scripts/yolo/`、`scripts/train/`、`scripts/eval/`、`scripts/infer/`。

### 1.2 第一阶段 Adapter（app/pipeline/stages/）
| Stage | 包装的研究脚本 | 对应 Phase |
|---|---|---|
| TeacherAnnotateStage | scripts/annotation/annotate_yolo.py | P1 |
| CrossCheckStage | scripts/loop/cross_check.py | P1 |
| ReviewStage | scripts/elevator/make_review_artifacts.py | P2 |
| BuildGTStage | scripts/elevator/apply_review.py | P2 |
| YOLOTrainStage | scripts/yolo/train_yolo.sh | P3 |
| EvaluateStage | scripts/eval/eval_det.py | P3 |
| TeacherFeedbackStage | scripts/elevator/run_teacher_feedback_prep.sh | P4 |
| TeacherTrainStage | scripts/train/train_lora.sh | P4 |
| ExportStage | scripts/yolo/export_yolo.py | P3/P7 |

### 1.3 迁移四阶段原则
1. wrap（Adapter 包装，保持历史行为）→ 2. refactor（内部重构）→ 3. move core logic（核心逻辑移入平台）→ 4. remove obsolete script（移除废弃脚本）。
**不要立即重写底层算法。**

## 2. Golden Workflow（第一条真实闭环）

### 2.1 为什么不用 dummy
PROJECT.md §9 明确：不要为了开发平台制造 dummy workflow；直接用当前真实两轮车闭环作为第一条 Golden Workflow。

### 2.2 立即任务链（等待人工复核）

```text
200 图人工复核（重点：class mismatch 40 / teacher_only 114 / yolo_only 49 / fragmentation）
  ↓
Independent GT（~350 框级）
  ↓
Evaluate YOLO v3（与 12 图 val 交叉验证）
  ↓
Evaluate Teacher
  ↓
Teacher feedback dataset（run_teacher_feedback_prep.sh）
  ↓
Teacher LoRA v1（train_lora.sh → teacher_tw_v1）
  ↓
下一轮 2K 标注修正 → v4（可选，reports/15 §4）
```

## 3. 复核任务（用户侧，200 图）

- 访问 http://127.0.0.1:8767/reviewer.html（研究侧工件；服务若失效：`python -m http.server 8767 --bind 127.0.0.1 --directory C:\Dev\locate_anything\outputs\elevator_review_test`）
- 教师框=实线（蓝=scooter / 红=bicycle），v3 框=橙色虚线；`←/→` 切图，`1` 保留 / `2` 类别错 / `3` 删除 / `4` 漏检，`D` 下载裁决
- 交付：`elevator_review_decisions.json` 放回 `outputs\elevator_review_test\` → 生成独立测试 GT 并评估 v3

## 4. 平台侧联动（复核完成后的 P0–P2 验收）

- P0 骨架、P1 Run Engine、P2 Review Platform 以"200 图复核 → 独立 GT"为验收数据（报告 03/04/05）；
- 独立测试 GT 一旦完成即 IMMUTABLE（报告 02 §5），后续模型只能读取，不允许训练污染；
- 独立测试 GT 同时进入教师反哺输入（报告 07）。

## 5. 风险与权衡

1. 200 图复核是人工阻塞项：平台开发可并行推进 P0–P2，但"真实指标"要等复核完成后才有意义。
2. 历史数据兼容：LBD 2408 份失配 txt（reports/11）等脏数据只读归档，不进新实体命名（报告 02 §9）。
3. 迁移节奏：Adapter 层越早冻结接口越好，避免每个阶段都改 Stage 契约导致返工。

## 6. 下一步

- [ ] 用户完成 200 图复核（人工阻塞项）
- [ ] 平台侧并行启动 P0（报告 03）
- [ ] 独立 GT 生成后按立即任务链推进（评估 v3 / 教师 / 反哺）

## 7. 关联

- PROJECT.md：§7、§8、§9、§10-F
- 研究报告：locate_anything reports/10、11、13、14、15
---

## 8. 立即任务进度（2026-08-16）

| 步骤 | 状态 | 结果 |
|---|---|---|
| 200 图人工复核 | ✅ | accept 196 / wrong_class 13 / delete 135 / missing 3 |
| Independent GT | ✅ | 200 图 / 212 框（scooter 125 / bicycle 87），空图 24 |
| Evaluate YOLO v3 | ✅ | F1 0.766（P 0.684 / R 0.871） |
| Evaluate Teacher | ✅ | F1 0.709（P 0.570 / R 0.938） |
| Teacher feedback dataset | ✅ | train 234 / val 12（293 框），recipe.json Windows 路径 |
| Teacher LoRA v1 | ⏳ | 待本地 conda 环境 deepspeed/训练链路评估（Windows 支持有限） |

- 运行时：全部改用本地 conda 环境 `locateflow`（C:\Conda\Envs\locateflow\python.exe），非特殊情况不涉及 WSL
- 下一轮：用反哺后教师重标注 2K 修正 → v4（可选，reports/15 §4）
---

## 9. 平台验证（2026-08-16）

- P0 验收达成（8767 可访问，前端联调）；P1 Run Engine 真实端到端：iter_0001（10 图切片，SAMPLE→TEACHER_ANNOTATE→CROSSCHECK，WSL 分派）COMPLETED
- 研究 scripts + Eagle 已迁入工程仓库（自包含）；运行时 WSL 优先 + Windows conda 回退（reports/12）
- 教师反哺数据与独立 GT 已就绪；教师 LoRA v1 待训练链路小步验证
---

## 10. 平台验证更新（2026-08-17）

- P2 验收达成：200 图 / 344 框可通过平台完整人工审核（iter_0003）；iter_0002 全管线含人工裁决与 GT 生成
- 平台 Review 队列与独立测试 GT 数据对齐（Golden Workflow 数据同时服务 P2 验收）