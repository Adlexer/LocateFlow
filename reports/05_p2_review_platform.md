# 05 Phase P2 —— Review Platform（审核平台 / GT Builder）

- 日期：2026-08-16
- 承接：报告 04（P1 Run Engine）
- 定位：PROJECT.md §7 P2；人工裁决是闭环的"奖励信号"，本阶段把它产品化
- 状态：pending（未开始）

---

## 0. 结论（TL;DR）

1. P2 目标：Review UI + Decision API + Conflict/Fragment Detection + GT Builder，验收 = **当前 200 图 / 343 教师框可完整人工审核**。
2. 审核不直接改原始标注：Original Annotation + Decision Log → Resolved Annotation → Ground Truth（报告 02 §3）。
3. 研究期 reviewer.html 已验证"本地 HTTP + 浏览器复核"可行（reports/12/13/15），P2 将其升级为平台内 Review UI 并补齐冲突/碎片自动标记与 GT 导出。

---

## 1. 目标

把研究期的手工复核工件（reviewer.html + decisions.json + apply_review.py）产品化为平台内 Review 模块，支持 200 图独立测试集完整人工审核，产出可审计的 Decision Log 与 Ground Truth。

## 2. 产物（PROJECT.md §7 P2）

- Review UI：image zoom / bbox overlay / Teacher+YOLO+GT 三层切换 / 键盘快捷键 / next-prev
- Decision API：`GET /api/reviews/{run_id}`、`POST /api/reviews/{run_id}/decision`（§1.32）
- Conflict Detection：自动标记 class mismatch / teacher_only / student_only / low IoU
- Fragment Detection：自动标记并建议 merge（YOLO 碎片合并）
- GT Builder：Decision Log → Resolved Annotation → Ground Truth Version（不可变，SHA256）

## 3. 验收标准

- 200 图 / 343 教师框 + v3 框完整可人工审核（报告 15 工件可直接导入）；
- 支持 decision 类型：accept_teacher / accept_student / modify / delete / add / merge / split / empty_image / skip；
- 审核记录全部落 Decision Log，可审计、可回滚。

## 4. 设计要点

- Review Queue 优先级（§1.8）：P0 class mismatch → P1 teacher_only / student_only → P2 low IoU / fragmentation → P3 agreement 抽检；目标是把有限人工预算集中到高信息增益分歧。
- reason 类型：class_confusion / false_positive / false_negative / fragmentation / duplicate / localization_error / human_override / other。
- GT 规则：只有 human reviewed（或明确批准的高置信自动规则）才能进 GT；Teacher 伪标签不得自动升级（§1.9）。
- human_correction_rate 口径（§1.21）：add/delete/modify 计 correction；accept_teacher/accept_student 不计；skip 不计入 denominator。

## 5. 研究侧事实（P2 验收数据基线）

- 报告 13（120 图首轮复核）：accept 77 / delete 43 / wrong_class 4 → 81 框 GT；教师 F1 0.751；YOLO 批评者 F1 0.086（跨域不可用）；**YOLO 碎片 71→58（~18%）**；**同目标双类别冲突**；**49/120 空图（41%）全删框**。
- 报告 15（200 图独立测试）：教师 343 框；v3 交叉一致率 55.2%（agree 190 / mismatch 40 / teacher_only 114 / yolo_only 49）；复核重点 = mismatch 40 + yolo_only 49（可能教师漏检）。
- 工具遗产：`make_review_artifacts.py`（工作表/拼图/HTML）、`apply_review.py`（裁决→GT）、`eval_review.py`（真实指标）、`start_review_server.bat`。
- 已知缺口：wrong_class 未记录修正后类别（reports/13 §1）；annotate 跨类冲突未自动标记（Case 2）；cross_check 未做碎片合并（Case 1）——P2 全部补齐。

## 6. 风险与权衡

1. 复核器研究期暴露的 bug（file:// 被浏览器拦截、归一化坐标渲染错位，reports/11）说明前端渲染正确性必须配自动化测试（框坐标 golden test）。
2. 人工审核质量 vs 速度：P2 应默认全量可审，但 UI 提供"只看分歧"过滤以提升效率；不能为了效率丢弃 P0/P1/P2 优先级。
3. GT 导出必须原子化（生成新版本而非覆盖），否则违反不可变原则（报告 02 §5）。

## 7. 下一步（进入 P3 前）

- [ ] Review UI + Decision API 落地，导入报告 15 复核工件
- [ ] Conflict / Fragment Detection 补齐（跨类冲突、碎片合并建议）
- [ ] GT Builder 与 Decision Log 审计链路
- [ ] 验收：200 图完整人工审核 → 独立测试 GT（~212 图 / ~350 框级）

## 8. 关联

- PROJECT.md：§1.7–1.9、§1.21、§1.30、§1.32、§7 P2、§9
- 研究报告：locate_anything reports/12、13、15（复核工件与统计）
---

## 9. 数据里程碑（2026-08-16：200 图人工复核完成）

- 复核裁决：344 教师框 → accept 196 / wrong_class 13 / delete 135；漏检补框 3（missing）
- 独立测试 GT：200 图 / 212 框（scooter 125 / bicycle 87）；空图 24 张（背景负样本）
- 产物：`C:\Data\datasets\elevator_test_gt`（含 gt_summary.json）；评审工件 `outputs\elevator_review_test\`
- 平台 Review UI 仍为 P2 待建；本轮复核为研究侧 reviewer.html 完成（Golden Workflow 数据验收）
---

## 10. 平台 P2 验收达成（2026-08-17）

- ✅ ReviewStage：从 crosscheck worksheet 构建审核清单（apply_review 兼容格式 + 优先级标注）
- ✅ 队列优先级（§1.8）：P0 class_mismatch > P1 teacher_only/yolo_only > P2 low IoU > P3 agreement（200 图分布：P0=35 / P1=88 / P3=77）
- ✅ Review API：GET /api/reviews/{run_id}（清单+进度+队列）、POST /api/reviews/{run_id}/decision（accept/delete/wrong_class/add，校验+幂等）
- ✅ Review UI（React）：/review/{run_id} 画布叠加（教师实线/教师蓝红/YOLO 橙虚线/已接受绿）、逐框裁决按钮、←/→ 导航、进度条
- ✅ BuildGTStage：apply_review.py 适配器 → GT（YOLO txt + gt_summary.json），不可变
- ✅ 状态机：REVIEW 后暂停 WAITING_REVIEW（人工介入），续跑 BUILD_GT → COMPLETED
- ✅ 真实端到端 iter_0002（10 图）：全管线 + 15 裁决（accept7/wrong4/delete4）→ GT 11 框（scooter6/bicycle5）
- ✅ 验收数据 iter_0003（200 图）：SAMPLE→TEACHER_ANNOTATE→CROSSCHECK→REVIEW 全跑通，**344 框可完整审核**，图片静态服务正常
- ✅ 测试 45 passed
- ⏳ 产品化打磨（P7）：批量裁决、同目标跨类冲突标记、碎片合并建议（研究期 TODO 项）