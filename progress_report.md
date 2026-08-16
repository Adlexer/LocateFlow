# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0✅、P1✅、P2✅、P3✅ 核心、**P4 核心✅**——Teacher Feedback/Train Stage + Teacher Registry + Regression Gate 全链路验证；下一步：真实 LoRA-vs-base 回归评估 + P5 Convergence Engine）

---

## Completed

- reports/ 00–12 + INDEX；UTF-8 无 BOM
- 独立测试 GT 212 框；v3 F1 0.766 > 教师 0.709；反哺数据；conda+requirements；WSL 策略（reports/12）
- P0（8767+前端）；P1 Run Engine；P2 Review（200 图/344 框可审核）；P3 训练（EvaluateStage 复现 v3 mAP50 0.995）
- **P4 Teacher Feedback**：
  - TeacherFeedbackStage：GT→LoRA 数据（iter_0008：tw_hgt 320 图/293 框 → train234/val12/recipe）
  - TeacherTrainStage：train_lora.sh 适配器（WSL deepSpeed；iter_0009：3 steps，loss 1.5618，全量 LoRA checkpoint）
  - Teacher Registry + Regression Gate（§1.25）：提升 VALIDATED+ 需 PASSED 门禁；生命周期 CANDIDATE→VALIDATED→RELEASED→ACTIVE→回滚 全验证
  - 测试 55 passed
  - 修复：train_lora.sh MAX_SEQ bug

---

## In Progress

- 真实回归评估：locateanything_tw_v1（LoRA）vs base 在独立 GT 上 F1/IoU（当前 regression 为占位）
- P5 Convergence Engine（收敛计算器/质量看板/自动报告）——下一步
- 全量复训长任务；教师 LoRA 正式 150 steps

---

## Next Step

1. P5：Convergence Calculator + Quality Dashboard + Automatic Report（接入 Run/Metric 数据）
2. 真实教师回归评估（LoRA vs base，独立 GT）
3. P6 Agent Integration / P7 生产基线

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-17 00:xx] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。
- [2026-08-17 01:02] 继续（P3→P4 推进）

---

## Timeline

- [2026-08-17 01:02] P4 实现：TeacherFeedback/TeacherTrain Stage + Regression Gate + Teacher Registry 门禁
- [2026-08-17 01:02] iter_0008：教师反哺数据（train234/val12）；iter_0009：LoRA 3 steps（loss 1.5618，checkpoint 全量）
- [2026-08-17 01:02] 生命周期验证：locateanything_tw_v1 CANDIDATE→…→ACTIVE→回滚；门禁阻断/放行实测
- [2026-08-17 01:02] 修复 train_lora.sh MAX_SEQ bug；测试 55 passed

---

## Notes

- 事实基线：v3 mAP50 0.995（平台复现）；教师 F1 0.709 / v3 F1 0.766（200 图独立 GT）
- 教师 LoRA 训练为 WSL 特殊场景（deepSpeed，reports/12 §R）；Windows 回退不适用
- 端口：8767=平台；5173=Vite dev
- 平台进程：uvicorn session（PID 24200 @ 8767）
- 编码约定：reports/ 统一 UTF-8（无 BOM）