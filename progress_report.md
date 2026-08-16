# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0✅、P1✅、P2✅、P3✅、P4✅ 核心、**P5✅ 核心**——收敛计算器+自动报告，真实数据 NOT_CONVERGED；下一步：真实教师回归评估 + P6 Agent Integration）

---

## Completed

- reports/ 00–12 + INDEX；UTF-8 无 BOM
- 独立测试 GT 212 框；v3 F1 0.766 > 教师 0.709；反哺数据；conda+requirements；WSL 策略（reports/12）
- P0（8767+前端）；P1 Run Engine；P2 Review（200 图/344 框可审核）；P3 训练（复现 v3 mAP50 0.995）；P4 教师反馈（LoRA 3steps + Registry + 门禁）
- **P5 Convergence Engine**：
  - 收敛计算器（§1.21-1.22）：修正率<5%、一致率>95%、窗口≥500、连续 2 轮 + 辅助 gate 类别混淆<1%
  - ConvergenceService 从 runs 自动构建轮次；GET /api/convergence
  - 自动报告：ReportService 生成 reports/platform/{progress,result,INDEX}.md（Run/Model 数据驱动）
  - 真实验证：iter_0001-0009 → NOT_CONVERGED（一致率 46.7%~55.2%）
  - 测试 62 passed

---

## In Progress

- 真实教师回归评估：locateanything_tw_v1（LoRA）vs base 在独立 GT 上 F1/IoU（当前 regression 占位）
- P6 Agent Integration（skill=API 客户端）——下一步
- 全量复训长任务；教师 LoRA 正式 150 steps

---

## Next Step

1. 真实教师回归评估（LoRA vs base，独立 GT）→ 覆盖占位 regression
2. P6 Agent Integration：skills/annotation-yolo-loop 重写为 API 客户端
3. P7 生产基线（全能力清单 + 验收 A–F）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-17 00:xx] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。
- [2026-08-17 01:08] 继续（P4→P5 推进）

---

## Timeline

- [2026-08-17 01:08] P5 实现：convergence.py（计算器+服务）+ report_service.py（自动报告）+ API + Dashboard 收敛区
- [2026-08-17 01:08] 真实数据验证：iter_0001-0009 → NOT_CONVERGED（一致率 46.7%~55.2%）；自动报告生成于 reports/platform/
- [2026-08-17 01:08] 测试 62 passed；报告/双报告更新

---

## Notes

- 事实基线：v3 mAP50 0.995（平台复现）；教师 F1 0.709 / v3 F1 0.766（200 图独立 GT）
- 收敛：NOT_CONVERGED（一致率 55.2% 距 95% 远；修正率 43.9% 距 5% 远）
- reports/platform/ 为平台自动生成（不入库，可再生）
- 端口：8767=平台；5173=Vite dev
- 平台进程：uvicorn session（PID 4376 @ 8767）
- 编码约定：reports/ 统一 UTF-8（无 BOM）