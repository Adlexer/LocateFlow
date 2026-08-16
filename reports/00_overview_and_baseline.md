# 00 项目总览与事实基线

- 日期：2026-08-16
- 分支：工程落地项目（自 locate_anything 研究项目拆分）
- 定位：LocateFlow 工程项目的立项文档；说明项目从哪来、解决什么问题、当前已验证的事实基线
- 状态：done（基线已冻结并记录）

---

## 0. 结论（TL;DR）

1. LocateFlow 是自 `C:\Dev\locate_anything` 研究项目拆分出的**工程落地项目**，把已验证的研究成果固化为可脱离 Agent 运行的本地视觉数据闭环平台（Web UI / CLI / Agent 三端共用同一套 Domain + Pipeline + Control Plane）。
2. 业务域固定为**两轮车检测（2 类）**：`scooter`（电动两轮车）/ `bicycle`（自行车/电瓶车类似物）；明确排除 `gas cylinder` 与 `battery`。
3. 研究侧已验证的事实基线（截至 2026-08-16，来源 locate_anything reports/10–15）：教师 LocateAnything ~3.83B + LoRA；学生 YOLO26s v3 在人工 GT val 上 mAP50 0.995 / mAP50-95 0.954；独立测试 200 图教师-YOLO 一致率 55.2%，**待人工复核生成独立 GT**。
4. 工程侧第一阶段不做 dummy workflow：直接把"200 图人工复核 → 独立 GT → 评估 → 教师反哺"作为 **P0/P1/P2 的真实业务验收数据**（Golden Workflow）。

---

## 1. 项目来源与拆分动机

- 研究项目 `locate_anything` 已经完成：LocateAnything 源码/权重/环境探索（报告 01–03）、生成模式基准（04）、LoRA/SFT 预研（05）、真实小数据集标注与微调验证（06）、真实标注反馈闭环（07）、YOLO 选型（08）、YOLO 训推框架（09）、闭环管线设计（10）、电梯场景泛化（11）、两轮车交叉标注闭环（12–15）。
- 研究阶段结论：教师-学生-人工闭环在机制上已端到端跑通，但**都是脚本 + Agent 编排**，普通用户无法脱离 Agent 使用。
- 拆分动机（PROJECT.md §0.1）：把研究项目的散装脚本与经验沉淀为**统一平台**，让"Dataset → Annotation → Review → GT → Training → Evaluation → Model → Feedback"成为可审计、可恢复、可回滚的系统。

## 2. 平台定义与边界

LocateFlow 是本地视觉数据闭环平台，不是：

- ❌ Agent Skill 集合 / 脚本集合 / 单纯 Reviewer / YOLO 训练器 / VLM Demo
- ✅ 统一闭环系统：最终用户脱离 Agent，仅通过 Web UI 完成一轮标注-审核-训练-评估

三端（Web UI / CLI / Agent）必须调用**同一套 Domain Model + Pipeline Engine + Control Plane API**。

## 3. 当前业务域（Two-Wheel Vehicle Detection）

| 项 | 值 |
|---|---|
| 类别 | 0: scooter（electric scooter / electric two-wheel scooter）；1: bicycle（bicycle / ebike-like bicycle） |
| 排除 | gas cylinder、battery（教师对煤气罐/电瓶区分能力不足，多类别命名混淆是主要噪声源） |
| 扩展原则 | 未来新增类别必须新建 Dataset / Project Version，不允许污染当前两轮车闭环 |

## 4. 已验证事实基线（截至 2026-08-16）

### 教师（Teacher）
- LocateAnything ~3.83B；Base `~/data/models/LocateAnything-3B`；LoRA `~/data/lora_gas/run_v{n}`（研究基线：LoRA r=64 + sdpa + seq≤2048 + DS ZeRO-1 torch_adam，16GB 单卡顶格）
- 真实指标（两轮车 120 图人工 GT，reports/13）：教师 P 0.621 / R 0.951 / F1 0.751（高召回、精度被误检+类别翻转拖累）

### 学生（Student）
- YOLO26s / Ultralytics 8.4.118 / WSL conda `yolo`
- v3：batch=32 / lr=0.005 / freeze=10，best@epoch49（early-stop@99）
- 人工 GT val（12 图 / 9 实例，reports/14）：mAP50 0.995 / mAP50-95 0.954 / P 0.924 / R 0.979
- 对比：v1（120 伪标签）mAP50 0.757；v2（120 人工 GT）mAP50 0.504（best@epoch1，数据量不足）

### 独立测试集（200 图，reports/15）
- 采样：wave2_ebike 100 + ebike_like 100，seed 7，与训练集零重叠
- 教师 2 类标注：343 框（scooter 168 / bicycle 175）
- v3 交叉校验一致率 **55.2%**：agree 190 / class_mismatch 40 / teacher_only 114 / yolo_only 49
- 复核工件已生成（reviewer.html，http://127.0.0.1:8767），**待人工复核生成独立测试 GT**

> 重要口径：55.2% 只能作为 disagreement mining 指标，**不能作为最终模型准确率**；所有模型质量结论必须来自独立 GT（PROJECT.md 设计原则 #12）。

## 5. 设计原则（PROJECT.md §0.2，工程红线）

1. Run = 可复现边界
2. Dataset Manifest = 数据事实源
3. Artifact = 实验事实源
4. Decision Log = 人工裁决事实源
5. Pipeline State = 执行事实源
6. Model Registry = 模型生命周期事实源
7. SQLite 仅作索引，不作事实源
8. Agent 不拥有工作流状态
9. UI 不直接调用底层训练脚本
10. 现有 scripts 第一阶段通过 Adapter 接入，不立即推倒重写
11. 自动化必须可审计、可恢复、可回滚
12. 模型质量结论必须来自独立 GT，不把 Teacher 伪标签当 GT
13. 优先单机稳定，不为跨平台/分布式/多租户提前付出复杂度

## 6. 阶段划分总览（详见各阶段报告）

| 报告 | 阶段 | 一句话验收 |
|---|---|---|
| 03 | P0 Platform Skeleton | localhost:8767 可访问 |
| 04 | P1 Run Engine | sample→teacher→crosscheck 一键运行 |
| 05 | P2 Review Platform | 200 图 / 343 教师框可完整人工审核 |
| 06 | P3 Student Training | 平台复现 v3 mAP50≈0.995 |
| 07 | P4 Teacher Feedback | teacher_tw_v1 可注册/评估/promote/rollback |
| 08 | P5 Convergence Engine | 自动判定 CONVERGED |
| 09 | P6 Agent Integration | Agent 不直接修改 Artifact |
| 10 | P7 Production Baseline | v1.0 全能力清单达成 |

## 7. 关联

- 工程规范：`PROJECT.md`（§0 基线、§7 路线图、§8 迁移、§9 立即任务）
- 研究事实：`C:\Dev\locate_anything\reports\`（01–15 + INDEX）
- 状态维护：根目录 `progress_report.md`（进行到哪）、`result_report.md`（已确认成果）
---

## 8. 基线更新（2026-08-16 晚：200 图独立人工 GT 完成）

| 模型 | P | R | F1 | 说明 |
|---|---|---|---|---|
| 教师（LocateAnything） | 0.570 | 0.938 | 0.709 | 高召回、低精度（误检+类别混淆） |
| YOLO v3（碎片合并） | 0.684 | 0.871 | 0.766 | **首次在独立人工 GT 上超越教师** |

- 独立测试 GT：200 图 / 209 框（+3 漏检框，apply_review 口径 212）；空图 24 张
- 人工修正率：151/344 ≈ 43.9%（delete 135 + wrong_class 13 + missing add 3）
- 教师反哺数据集已生成（train 234 / val 12，293 框，recipe.json 为 Windows 路径）