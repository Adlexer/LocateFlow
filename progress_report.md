# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0✅、P1✅ 核心、**P2✅ 验收达成**（200 图/344 框可完整人工审核；Review UI+Decision API+GT Builder 全链路）；下一步 P3 Student Training）

---

## Completed

- reports/ 阶段报告体系（00–12 + INDEX），UTF-8 无 BOM
- 独立测试 GT 212 框；评估 v3 F1 0.766 > 教师 0.709；教师反哺数据 train234/val12
- 本地 conda + requirements；WSL 策略（reports/12）；scripts+Eagle 自包含
- **P0 验收**：8767 可访问；前端 build 联调（Dashboard+Runs）
- **P1 Run Engine**：Scheduler+GPU Lock、幂等 Stage、RunService、runs API；真实端到端 iter_0001
- **P2 Review Platform 验收达成**：
  - ReviewStage（清单+优先级队列）、ReviewService（决策日志+校验）、BuildGTStage（apply_review 适配器→GT）
  - Review API：GET /api/reviews/{id}、POST /api/reviews/{id}/decision；Review UI（/review/{id}，画布叠加+逐框裁决+快捷键）
  - 状态机 REVIEW→WAITING_REVIEW 暂停→续跑 BUILD_GT→COMPLETED
  - 真实端到端 iter_0002（10 图全管线+15 裁决→GT 11 框）；iter_0003（200 图，344 框可审核）
  - 测试 45 passed

---

## In Progress

- P3 Student Training（YOLOTrainStage/EvaluateStage + Student Registry）——下一步
- 教师 LoRA v1 小步验证（WSL deepSpeed）
- P2 产品化打磨（批量裁决/冲突标记/碎片合并建议，P7 收尾）

---

## Next Step

1. P3：YOLOTrainStage 经 Runtime 分派 WSL 训练（复现 v3 mAP50≈0.995）+ EvaluateStage + Student Registry
2. 教师 LoRA v1 小步验证（50–150 steps）
3. P4 Teacher Feedback（GT→LoRA 数据→teacher_tw_v1）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-17 00:xx] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。
- [2026-08-17 00:33] 继续

---

## Timeline

- [2026-08-17 00:33] P2 实现：ReviewStage/ReviewService/BuildGTStage + Review API + React Review UI + 状态机 WAITING_REVIEW 暂停/续跑
- [2026-08-17 00:33] 真实端到端 iter_0002：10 图全管线 + 15 裁决（accept7/wrong4/delete4）→ GT 11 框（scooter6/bicycle5）
- [2026-08-17 00:33] P2 验收 iter_0003：200 图全管线（WSL 标注+交叉校验）→ 344 框可审核（P0=35/P1=88/P3=77）
- [2026-08-17 00:33] 测试 45 passed；报告/双报告更新

---

## Notes

- 事实基线：教师 F1 0.709 / v3 F1 0.766（200 图独立 GT）；v3 mAP50 0.995（12 图 val）
- 运行时：WSL teacher=locate_anything_sft / student=yolo / platform=locateflow；Windows 回退 locateflow
- 端口：8767=平台；5173=Vite dev
- 平台进程：uvicorn session（PID 14944 @ 8767）
- 编码约定：reports/ 统一 UTF-8（无 BOM）