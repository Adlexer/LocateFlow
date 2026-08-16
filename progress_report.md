# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0✅、P1✅、P2✅（200 图/344 框可审核）；**P3 核心✅**——YOLOTrain/Evaluate Stage + Student Registry，EvaluateStage 平台复现 v3 mAP50 0.995；下一步 P4 Teacher Feedback + 全量复训长任务）

---

## Completed

- reports/ 00–12 + INDEX；UTF-8 无 BOM
- 独立测试 GT 212 框；v3 F1 0.766 > 教师 0.709；反哺数据 train234/val12；conda+requirements；WSL 策略（reports/12）
- P0 验收（8767+前端）；P1 Run Engine（iter_0001 e2e）；P2 Review（iter_0002 含裁决→GT；iter_0003 200 图/344 框可审核）
- **P3 Student Training**：
  - YOLOTrainStage（recipe 驱动，WSL yolo env 分派）+ EvaluateStage（val_yolo.py → metrics JSON）
  - Student Registry（ModelService + API：register/promote/rollback；不可变版本+history）
  - 回归验证：EvaluateStage 复现 v3 **mAP50 0.995 / mAP50-95 0.9537**（§6.4 基准）
  - 训练链路：iter_0006 训练（2 epochs）→ iter_0007 评估（mAP50 0.7026）；注册 v3(VALIDATED) + v4_candidate(CANDIDATE)
  - 测试 50 passed

---

## In Progress

- P4 Teacher Feedback（TeacherFeedbackStage/TeacherTrainStage + Teacher Registry + Regression Gate）——下一步
- 全量复训长任务（200 epochs @ 2K，平台内）
- 教师 LoRA v1 小步验证

---

## Next Step

1. P4：TeacherFeedbackStage（GT→LoRA 数据）+ TeacherTrainStage（WSL locate_anything_sft）+ Teacher Registry + Regression Gate → teacher_tw_v1
2. 全量复训（平台内长任务）复现 v3 完整训练
3. 教师 LoRA v1 小步验证（50–150 steps）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-17 00:xx] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。
- [2026-08-17 00:50] 继续（P2→P3 推进）

---

## Timeline

- [2026-08-17 00:50] P3 实现：train_yolo_generic.py/val_yolo.py + YOLOTrain/Evaluate Stage + ModelService/API
- [2026-08-17 00:50] EvaluateStage 平台复现 v3：mAP50 0.995 / mAP50-95 0.9537（回归基准）
- [2026-08-17 00:50] 训练链路验证：iter_0006 YOLO_TRAIN（tw2k 2 epochs）→ iter_0007 EVALUATE（mAP50 0.7026）；注册 v3 + v4_candidate
- [2026-08-17 00:50] 修复：训练权重默认路径（仓库内 yolo26s.pt）、EVALUATE model 路径翻译
- [2026-08-17 00:50] 测试 50 passed；报告/双报告更新

---

## Notes

- 事实基线：v3 mAP50 0.995 / mAP50-95 0.9537（平台复现）；教师 F1 0.709 / v3 F1 0.766（200 图独立 GT）
- 运行时：WSL teacher=locate_anything_sft / student=yolo / platform=locateflow；Windows 回退 locateflow
- 端口：8767=平台；5173=Vite dev
- 平台进程：uvicorn session（PID 8804 @ 8767）
- 编码约定：reports/ 统一 UTF-8（无 BOM）