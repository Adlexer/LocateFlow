# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0✅–P5✅、**P6✅**（Agent Integration：SKILL.md + lf_client.py）；真实教师回归已完成（3-step LoRA 未过门禁 → REJECTED）；下一步 P7 生产基线）

---

## Completed

- reports/ 00–12 + INDEX；UTF-8 无 BOM
- 独立测试 GT 212 框；v3 F1 0.766 > 教师 0.709；反哺数据；conda+requirements；WSL 策略（reports/12）
- P0 骨架/引擎；P1 Run Engine；P2 Review；P3 训练（复现 v3 mAP50 0.995）；P4 教师反馈（真实回归：3-step LoRA 未过门禁→REJECTED）；P5 收敛
- **P6 Agent Integration**：
  - scripts/lf_client.py（API 客户端，stdlib 零依赖；project/run/review/train/eval/model/convergence/report）
  - skills/annotation-yolo-loop/SKILL.md（硬性规则：只走 API、不拥有状态、不可变、不伪造 human 裁决；命令表+闭环示例）
  - 实测通过（run-list/convergence/model-list/report-generate）

---

## In Progress

- P7 Production Baseline（全能力清单 + 验收 A–F + tiny fixture 端到端）——下一步
- 全量复训长任务；教师 LoRA 正式 150 steps（GT 累积后）

---

## Next Step

1. P7：全能力清单逐项验收；10-images tiny fixture 端到端；Agent 端到端用例（建 Run→推进→不写 Artifact）；文档/launcher 收尾
2. 教师 LoRA 正式训练（150 steps，GT 累积后）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-17 00:xx] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。
- [2026-08-17 01:13] 继续（真实回归评估 → P6 推进）

---

## Timeline

- [2026-08-17 01:13] 真实教师回归：base F1 0.7273 vs LoRA(3steps) 0.6400 → 未过门禁 → locateanything_tw_v1 REJECTED
- [2026-08-17 01:13] P6：lf_client.py + SKILL.md；命令实测通过；stdout UTF-8 修复

---

## Notes

- 事实基线：v3 mAP50 0.995；教师 base F1 0.709（200 图）/ 0.727（20 图子集）
- 收敛 NOT_CONVERGED；教师 LoRA 冒烟未通过回归
- 端口：8767=平台；5173=Vite dev；平台进程 PID 2704
- 编码约定：reports/ 统一 UTF-8（无 BOM）