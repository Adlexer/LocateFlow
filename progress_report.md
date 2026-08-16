# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（P0 验收达成 8767 + 前端联调；P1 Run Engine 核心落地并真实端到端验证 iter_0001 COMPLETED（WSL 分派）；下一步按阶段推进 P2 Review 与 P3 训练）

---

## Completed

- reports/ 阶段报告体系（00–12 + INDEX），UTF-8 无 BOM，无乱码
- 200 图复核 → 独立测试 GT 212 框；评估 v3 F1 0.766 > 教师 0.709；修正率 43.9%
- 教师反哺数据 train 234 / val 12；本地 conda locateflow（Windows）+ requirements.txt/lock；WSL envs 复用+新建 + runtime.py（reports/12）
- **P0 验收达成**：平台接管 127.0.0.1:8767（health/Dashboard/API）；前端 npm install+build，Dashboard 含 Runs；研究 scripts（75）+ Eagle/Embodied 迁入自包含
- **P1 Run Engine**：Scheduler+GPU Lock（跨边界文件锁）、Stage 基座（fingerprint 幂等）、Sample/TeacherAnnotate/CrossCheck Adapter、Run 持久化 + API（create/start/status）
- **真实端到端**：iter_0001（10 图切片）SAMPLE→TEACHER_ANNOTATE（WSL ~27s）→CROSSCHECK（WSL v3）COMPLETED；SAMPLE 幂等 SKIPPED；crosscheck 真实产物（agree 7/mismatch 4/teacher_only 4/yolo_only 3）
- 测试 38 passed（含 scheduler/stages/run_service/api_runs）

---

## In Progress

- P2 Review Platform（REVIEW/BUILD_GT 阶段 + Review UI/Decision API）——下一步
- P3 Student Training（YOLOTrain/Evaluate Stage + Student Registry）
- 教师 LoRA v1 小步验证（WSL deepSpeed）

---

## Next Step

1. P2：ReviewStage/BuildGTStage Adapter + Review API + 200 图复核队列接入
2. P3：YOLOTrainStage 经 Runtime 分派 WSL 训练/评估 + Student Registry
3. 教师 LoRA v1 小步验证（50–150 steps，WSL locate_anything_sft）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:xx] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:xx] 可以评估一下使能wsl相关收益和风险：……我同意改为 wsl 支持，必要时候回退 windows conda。对应的，你需要在 wsl 上也建立或者复用conda环境。
- [2026-08-16 23:47] 按照你的计划推进，没有重大阻塞或者决策项之前不需要停下询问。

---

## Timeline

- [2026-08-16 23:47] P0 验收：平台接管 8767；前端 npm install + build + Runs 展示
- [2026-08-16 23:47] 研究 scripts + Eagle/Embodied 迁入工程仓库（自包含）
- [2026-08-16 23:47] P1 实现：Scheduler/GPU Lock、Stage 基座+三 Stage、RunService、runs API；修复 WSL 子进程 utf-8 解码、教师模型默认路径
- [2026-08-16 23:47] 真实端到端 iter_0001 COMPLETED（SAMPLE 幂等 SKIP + 教师/交叉校验 WSL 分派）
- [2026-08-16 23:47] 测试 38 passed；文档/报告更新

---

## Notes

- 事实基线：教师 F1 0.709 / v3 F1 0.766（200 图独立 GT）；v3 mAP50 0.995（12 图 val）
- 运行时：WSL teacher=locate_anything_sft / student=yolo / platform=locateflow；Windows 回退全角色 locateflow
- 端口：8767=平台（P0 验收）；5173=Vite dev
- 平台进程：uvicorn session（PID 28824 @ 8767，conda env）
- 编码约定：reports/ 统一 UTF-8（无 BOM）