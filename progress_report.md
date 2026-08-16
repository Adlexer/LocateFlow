# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0–P6 全部达成；**P7 验收推进中**——§6.3 E2E 冒烟 PASS、17 项能力审计✅、数据集版本链注册；v1.0 发布收尾）

---

## Completed

- reports/ 00–12 + INDEX；UTF-8 无 BOM
- 独立测试 GT 212 框；v3 F1 0.766 > 教师 0.709；反哺数据；conda+requirements；WSL 策略（reports/12）
- P0 骨架；P1 引擎；P2 审核；P3 训练；P4 教师反馈（真实回归 REJECTED）；P5 收敛；P6 Agent 集成
- **P7 推进**：
  - §6.3 E2E 冒烟 PASS（scripts/e2e_smoke.py，iter_0012：10 图全管线 COMPLETED + GT）
  - §6.4 复现 v3 mAP50 0.995（iter_0004）
  - 17 项能力清单审计✅（reports/10 §9）
  - 数据集版本链注册：elevator_tw v1/v2/v3、independent_test_v1、tw_hgt v1

---

## In Progress

- v1.0 发布收尾：README/launcher 最终文档；版本固化
- 全量复训长任务；教师 LoRA 正式 150 steps（GT 累积后）

---

## Next Step

1. v1.0 发布：README 完整化（架构/API/CLI/环境）、版本号 v1.0.0、最终验收结论（reports/10）
2. 教师 LoRA 正式训练（150 steps，GT 累积后）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-17 00:xx] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。
- [2026-08-17 01:20] 继续（P7 推进）

---

## Timeline

- [2026-08-17 01:20] 新增 scripts/e2e_smoke.py；iter_0012 全管线 E2E 冒烟 PASS
- [2026-08-17 01:20] 注册数据集版本链（elevator_tw v1/v2/v3、independent_test_v1、tw_hgt v1）
- [2026-08-17 01:20] 能力清单审计 17 项（reports/10 §9）

---

## Notes

- 事实基线：v3 mAP50 0.995；教师 base F1 0.709（200 图）/ 0.727（20 图）
- 收敛 NOT_CONVERGED；教师 LoRA 冒烟未通过回归（REJECTED）
- 端口：8767=平台；5173=Vite dev；平台进程 PID 2704
- 编码约定：reports/ 统一 UTF-8（无 BOM）