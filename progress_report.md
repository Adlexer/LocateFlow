# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**WSL 优先 + Windows conda 回退（auto）**（reports/12）。

---

## Current Status

Running（独立测试 GT 评估完成：v3 F1 0.766 > 教师 0.709；运行时策略落定 WSL 优先 + 回退——WSL envs 复用 locate_anything_sft/yolo、新建 locateflow，平台 Runtime 抽象 auto 探测双端 23/23 通过）

---

## Completed

- reports/ 阶段报告体系（00–12 + INDEX），UTF-8 无 BOM，无乱码
- 200 图复核 → 独立测试 GT 212 框（scooter 125 / bicycle 87，空图 24）
- 独立 GT 评估：教师 F1 0.709（P 0.570/R 0.938）；YOLO v3 F1 0.766（P 0.684/R 0.871）；人工修正率 43.9%
- 教师反哺数据：tw_hgt 320 图/293 框 → train 234 / val 12 / recipe.json（Windows 路径）
- 本地 conda 环境 locateflow（Windows）：torch 2.9.0+cu130 / ultralytics 8.4.118 / transformers 4.57.1 / peft 0.12.0；requirements.txt + lock + setup_conda.ps1
- WSL 运行时策略落地（reports/12）：复用 locate_anything_sft / yolo（版本验证通过）；新建 WSL locateflow 平台环境（fastapi 0.141.1）
- 平台 Runtime 抽象：app/execution/runtime.py（WSL 探测 + auto 回退 + 分派命令构造）；测试 23/23（Windows conda 与 WSL 双端通过）
- P0 平台骨架（f0e5b64）：domain/storage/api/前端/launcher；conda 环境 8768 运行验证

---

## In Progress

- 教师 LoRA v1 训练链路（WSL deepSpeed 可用，待 GT 量/训练方案确认）
- P0 收尾：平台接管 8767 验收；前端 npm install + build
- P1 Run Engine（用 Runtime 抽象分派真实 GPU 任务）

---

## Next Step

1. P1 Run Engine：TeacherAnnotateStage / YOLOTrainStage 经 Runtime 抽象分派到 WSL（fallback Windows）
2. P0 正式验收（8767 接管）
3. 教师 LoRA v1：WSL locate_anything_sft + deepspeed 小步验证（50–150 steps）

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:28] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt
- [2026-08-16 23:28] 可以评估一下使能wsl相关收益和风险：你不能保证项目迁移之后每台机器都能开启wsl。但是退一步来说，本项目本身不具备推广性质，仅作为本地自用生产力工具，我觉得可以改成wsl支持，必要时候回退windows conda。对应的，你需要在wsl上也建立或者复用conda环境。

---

## Timeline

- [2026-08-16 23:28] 评估 WSL 收益/风险并落盘 reports/12；策略修订为 WSL 优先 + Windows conda 回退
- [2026-08-16 23:28] WSL 环境：复用 locate_anything_sft / yolo（版本与 CUDA 实测）；新建 locateflow 平台环境（fastapi 0.141.1）
- [2026-08-16 23:28] 平台 Runtime 抽象 app/execution/runtime.py + 测试；Windows conda 与 WSL 双端 23/23 通过；auto 探测 backend=wsl
- [2026-08-16 23:28] 文档同步：configs/locateflow.yaml 环境矩阵、README、reports/01 §12.1、INDEX 行 12

---

## Notes

- 事实基线：教师 F1 0.709 / v3 F1 0.766（200 图独立 GT）；v3 mAP50 0.995（12 图 val）
- 运行时矩阵：WSL teacher=locate_anything_sft / student=yolo / platform=locateflow；Windows 回退全角色 locateflow
- 编码约定：reports/ 统一 UTF-8（无 BOM）
- 端口：8767=复核服务（可停后平台接管）；8768=平台当前验证；5173=Vite dev
- 进程：复核服务 PID 15484；平台 PID 33896（Windows conda, 8768）；WSL 会话已按技能规范 disconnect