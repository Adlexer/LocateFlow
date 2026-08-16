# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0✅–P5✅；**真实教师回归评估完成**：3-step LoRA 未通过门禁 → locateanything_tw_v1 REJECTED（科学诚实）；下一步 P6 Agent Integration）

---

## Completed

- reports/ 00–12 + INDEX；UTF-8 无 BOM
- 独立测试 GT 212 框；v3 F1 0.766 > 教师 0.709；反哺数据；conda+requirements；WSL 策略（reports/12）
- P0–P5：平台骨架/引擎/审核/训练/教师反馈/收敛（详见 result_report）
- **真实教师回归评估**（eval_teacher_gt.py，20 图/17 GT 框）：
  - base F1 0.7273；LoRA(3steps) F1 0.6400 → **未通过门禁** → REJECTED
- 新增 reject API（REJECTED 状态）

---

## In Progress

- P6 Agent Integration（skills/annotation-yolo-loop → API 客户端）——下一步
- 全量复训长任务；教师 LoRA 正式 150 steps（GT 累积后）

---

## Next Step

1. P6：skills/annotation-yolo-loop/SKILL.md 重写为 Control Plane API 客户端（create_run/start/status/review/training/metrics/promote），验收=Agent 不直接改 Artifact
2. P7 生产基线（全能力清单 + 验收 A–F + tiny fixture 端到端）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-17 00:xx] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。
- [2026-08-17 01:12] 继续（P5→真实回归评估→P6 推进）

---

## Timeline

- [2026-08-17 01:12] 新增 scripts/eval/eval_teacher_gt.py + reject API
- [2026-08-17 01:12] 真实回归：iter_0010(base)/iter_0011(LoRA) 各标注 20 图 → base F1 0.7273 vs LoRA 0.6400 → 未过门禁 → locateanything_tw_v1 REJECTED

---

## Notes

- 事实基线：v3 mAP50 0.995；教师 base F1 0.709（200 图独立 GT）/ 0.727（20 图子集）
- 收敛 NOT_CONVERGED；教师 LoRA 冒烟未通过回归（需正式训练）
- 端口：8767=平台；5173=Vite dev；平台进程 PID 2704
- 编码约定：reports/ 统一 UTF-8（无 BOM）