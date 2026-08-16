# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0–P7 全部达成 + v1.0.0 发布；**最终 Web UI 闭环已交付**——10 页面 + Review 工作台 + Run Console，浏览器级验证通过）

---

## Completed

- reports/ 00–12 + INDEX；UTF-8 无 BOM
- 独立测试 GT 212 框；v3 F1 0.766 > 教师 0.709；反哺数据；conda+requirements；WSL 策略（reports/12）
- P0 骨架；P1 引擎；P2 审核；P3 训练；P4 教师反馈（真实回归 REJECTED）；P5 收敛；P6 Agent 集成
- **P7 推进**：
  - **最终 Web UI 闭环（reports/13）**：AntD+hash 路由；Dashboard/Projects/Datasets/Runs/RunDetail/Review/Training/Models/Evaluation/Reports/Settings 全部可操作；Review（§1.30）缩放/图层/快捷键/全套决策；Run Console（§1.31）动作+Logs/Artifacts/Metrics；后端+14 端点；67 tests
  - §6.3 E2E 冒烟 PASS（scripts/e2e_smoke.py，iter_0012：10 图全管线 COMPLETED + GT）
  - §6.4 复现 v3 mAP50 0.995（iter_0004）
  - 17 项能力清单审计✅（reports/10 §9）
  - 数据集版本链注册：elevator_tw v1/v2/v3、independent_test_v1、tw_hgt v1

---

## In Progress

- v1.0 发布收尾：README/launcher 最终文档；版本固化（✅）
- **最终 Web UI 闭环交付（reports/13）**（✅ 2026-08-17）
- **UI 修复轮（reports/14）**（✅ 2026-08-17）：Review 画框缺失（px() 4 元素）、Runs 链路校验（乱序/缺前置 422 + 逃生舱）+ 中文标签/流程图/实时告警、Sider 收缩溢出；73 tests
- **数据闭环（reports/15）**（✅ 2026-08-17）：数据集选择器（自动填版本+路径）、BUILD_GT 一键反哺注册版本、YOLO_TRAIN 自动用 GT data.yaml、4 套任务 config 模板；75 tests
- 全量复训长任务；教师 LoRA 正式 150 steps（GT 累积后）

---

## Next Step

1. ~~v1.0 发布：README/版本/验收~~（✅ 已发布）
2. 教师 LoRA 正式训练（150 steps，GT 累积后）
3. 可选 UI 增强：画布选区级 merge/split、per-run GPU 占用曲线（reports/13 §9）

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

- [2026-08-17 09:xx] 在 UI 上面，我只看到 dashboard 存在。对于全流程的闭环没有对应的 UI 操作吗？
- [2026-08-17 09:xx] 启动最终的Web UI设计之前，建议再次审阅一遍PROJECT.md，看看Web UI具体功能设计实现。除此之外，UI的实现你可以联网搜索相关资料，甚至查找相关UI设计skill，来辅助你完成UI设计。

- [2026-08-17 11:xx] UI 三问题修复（reports/14）：画框/链路守卫/收缩溢出

- [2026-08-17 12:xx] 数据闭环三项改进 + config 模板（reports/15）
