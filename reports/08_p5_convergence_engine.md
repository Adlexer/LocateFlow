# 08 Phase P5 —— Convergence Engine（收敛判定 / 质量看板 / 自动报告）

- 日期：2026-08-16
- 承接：报告 07（P4 Teacher Feedback）
- 定位：PROJECT.md §7 P5；把研究期"收敛准则"固化为平台自动判定
- 状态：in-progress（2026-08-17 核心达成：收敛计算器 + 自动报告；质量看板含收敛状态；真实数据验证 NOT_CONVERGED）

---

## 0. 结论（TL;DR）

1. P5 目标：Convergence Calculator + Quality Dashboard + Automatic Report，验收 = **自动判定 CONVERGED**。
2. 正式收敛条件（§1.22）：human_correction_rate < 5% 且 teacher_student_agreement > 95%，评估窗口 ≥ 500 boxes，且连续 2 轮成立；辅助 gate：class_confusion_rate < 1%。
3. 当前研究基线距收敛很远（一致率 55.2%、修正率 34.7%），但收敛引擎的价值正在于把"距离"量化并持续追踪。

---

## 1. 目标

把"标注质量稳定"从口号变成可自动判定的量化结论，并自动生成质量看板与报告（数据来自 Run/Metric/Dataset/Model/Decision，非人工复制粘贴）。

## 2. 产物（PROJECT.md §7 P5）

- Convergence Calculator：按收敛准则计算每轮指标与窗口判定
- Quality Dashboard：修正率 / 一致率 / 类别混淆率 / 碎片率 / 评估窗口 随轮次趋势
- Automatic Report：按 Run 数据生成 reports（含 progress/result/INDEX 三件套，§1.35–1.38）

## 3. 验收标准

- 平台自动判定 CONVERGED / NOT_CONVERGED，且给出判定依据（各子指标 + 窗口 + 连续轮数）；
- Dashboard 展示当前项目收敛状态与历史趋势。

## 4. 设计要点

- 指标口径（§1.21）：
  - Agreement：agree / mismatch / teacher_only / student_only + class_confusion_rate / fragmentation_rate / matched_IoU；
  - Model Accuracy：P / R / F1 / mAP50 / mAP50-95 / IoU（人工 GT）；
  - Human Review：human_correction_rate = (add+delete+modify) / all reviewed object decisions；skip 不计入 denominator。
- 收敛定义（§1.22）：`human_correction_rate < 5%` AND `teacher_student_agreement > 95%` AND `evaluation_window ≥ 500 boxes` AND 连续 2 轮；`class_confusion_rate < 1%` 为辅助 gate（不改变历史收敛定义，除非项目显式升级规范）。
- 报告自动生成：Report ID / Run ID / Date / Dataset / Model / Purpose / Conclusion / Status（§1.38）。

## 5. 研究侧事实（收敛基线）

- 报告 10：收敛准则首次定义（修正率 <5% 且一致率 >95% 连续 2 轮；建议按累计 ≥500 框窗口计算，防小样本噪声）。
- 报告 12：一致率 5.6%（bicycle 60 框全 teacher_only，批评者无跨域能力）。
- 报告 13：首轮人工修正率 43/124 = **34.7%**；教师 F1 0.751。
- 报告 15：v3 批评者一致率 **55.2%**（agree 190 / mismatch 40 / teacher_only 114 / yolo_only 49）。
- 趋势：9.8%（报告 11，3 类）→ 5.6%（12，旧批评者）→ 55.2%（15，v3 批评者）——一致率随域收窄 + 学生变强而显著改善，但距 95% 仍有距离；教师修正率待 200 图复核后给出新值。

## 6. 风险与权衡

1. 小样本窗口噪声（报告 10 §7.2）：单轮几十框时 5%/95% 阈值抖动大，必须用 ≥500 框累计窗口，P5 的 Calculator 应显式实现窗口聚合而非单轮快照。
2. 批评者独立性：YOLO 与教师同源于同一批伪标签修正数据，早期"独立性"有限（报告 10 §7.1）；一致率高可能只是"同源自洽"，需结合修正率与独立 GT 双看。
3. 收敛不等于业务完成：CONVERGED 只表示"标注质量稳定"，仍需要最终独立 GT 验证与导出回归（P3/P7）。

## 7. 下一步（进入 P6 前）

- [ ] Convergence Calculator + 窗口聚合实现
- [ ] Quality Dashboard
- [ ] Automatic Report 三件套（progress/result/INDEX）接入 Run 数据
- [ ] 用 200 图复核后的真实修正率/一致率验证判定逻辑

## 8. 关联

- PROJECT.md：§1.21–1.22、§1.35–1.38、§7 P5
- 研究报告：locate_anything reports/10、11、12、13、15
---

## 8. 真实指标更新（2026-08-16：200 图窗口）

- 人工修正率：**(3+135+13)/344 = 43.9%**（add 3 / delete 135 / modify(wrong_class) 13）
- 教师-YOLO 一致率：55.2%（agree 190 / mismatch 40 / teacher_only 114 / yolo_only 49）
- 评估窗口：344 框（未达 500 框门槛）→ 判定 **NOT_CONVERGED**
- 结论：距收敛（修正率<5% 且一致率>95%，≥500 框、连续 2 轮）仍远；v3 已能作有意义的第二意见（独立 GT F1 0.766）
---

## 9. 平台 P5 进度（2026-08-17）

- ✅ Convergence Calculator：`app/core/convergence.py`——修正率<5% 且 一致率>95%（≥500 框窗口、连续 2 轮）+ 辅助 gate 类别混淆<1%；一致率=agree/teacher_boxes，修正率=(add+delete+modify)/reviewed（skip 不入分母，§1.21）
- ✅ 数据源：ConvergenceService 从 runs/crosscheck.json + decisions.json 自动构建轮次（Run/Metric/Decision 驱动，非手抄）
- ✅ Automatic Report：`app/core/report_service.py` 生成 reports/platform/{progress_report,result_report,INDEX}.md（从 Runs/Models/Convergence 数据）
- ✅ API：GET /api/convergence、POST /api/reports/generate；Dashboard 显示收敛状态与阈值
- ✅ 真实数据验证（iter_0001-0009）：
  - iter_0001: 一致率 46.7%（10 图切片，无裁决→修正率无）
  - iter_0002: 一致率 46.7%、修正率 53.3%
  - iter_0003: 一致率 55.2%（344 框 < 500 窗口）
  - → **NOT_CONVERGED**（与研究结论一致，reports/08 §8）
- ✅ 测试 62 passed
- 设计注记：自动报告生成于 reports/platform/（避免覆盖根目录 skill 双报告与手工 INDEX）；reports/platform/ 不入库（可再生）
- ⏳ Quality Dashboard 深化（趋势图/每轮明细）为 P7 产品化项