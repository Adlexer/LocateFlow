# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–16 事实；建设本地视觉数据闭环平台，按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。运行时策略：**本地 conda 环境 locateflow，非特殊情况不使用 WSL**。

---

## Current Status

Running（双线：① 独立测试 GT 评估已完成——v3 F1 0.766 首次超越教师 0.709，教师反哺数据已生成；② 本地 conda 环境 locateflow 已建立并落地 requirements.txt，P0 平台在其上运行验证）

---

## Completed

- reports/ 阶段报告体系（00–11 + INDEX），UTF-8 无 BOM，无乱码
- 200 图复核服务上线（127.0.0.1:8767）并完成人工复核：accept 196 / wrong_class 13 / delete 135 / missing 3
- 独立测试 GT：200 图 / 212 框（scooter 125 / bicycle 87），空图 24 → C:\Data\datasets\elevator_test_gt
- 独立 GT 评估（IoU≥0.5，碎片合并）：教师 F1 0.709（P 0.570/R 0.938）；YOLO v3 F1 0.766（P 0.684/R 0.871）；人工修正率 43.9%
- 教师反哺数据集：tw_hgt 320 图 / 293 框 → train 234 / val 12 / recipe.json（Windows 路径）
- 本地 conda 环境 locateflow（python 3.10）：torch 2.9.0+cu130 / ultralytics 8.4.118 / transformers 4.57.1 / peft 0.12.0 / fastapi 0.141.1；CUDA 可用（5060 Ti）
- 依赖管理：requirements.txt（设计）+ requirements.lock.txt（锁定）+ scripts/setup_conda.ps1
- P0 平台骨架（f0e5b64）：domain/storage/api/前端骨架/launcher；17 tests passed；平台已在 conda 环境 127.0.0.1:8768 运行验证

---

## In Progress

- 教师 LoRA v1 训练链路评估（Windows conda 下 deepspeed 支持有限，需确定特殊场景方案）
- P0 收尾：复核完成后平台接管 8767 验收；前端 npm install + build
- P1 Run Engine（Run 状态机接线 + Job Scheduler + GPU Lock + Stage Adapter）

---

## Next Step

1. 评估教师 LoRA v1 训练可行性（本地 conda：deepspeed 或 torch_adam 替代方案；GT 293 框仍偏小，可先小步验证）
2. P0 正式验收（8767 接管）→ P1 Run Engine
3. 注册研究期数据集 Manifest（elevator_tw v1/v3、independent_test_v1、GT）到平台索引

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:xx] 并行处理，给我这边发起相应服务，我来完成人工复核。
- [2026-08-16 23:xx] 人工审核结果已落盘。项目再注意：1.注意需要配合本地conda环境使用 2.非特殊情况不再涉及wsl
- [2026-08-16 23:03] 新建conda环境，从头设计安装依赖：项目最终产出requirement.txt

---

## Timeline

- [2026-08-16 23:03] 处理 200 图复核结果：apply_review → 独立测试 GT（212 框）；eval_review → v3 F1 0.766 > 教师 0.709
- [2026-08-16 23:03] 教师反哺数据准备：tw_hgt（320 图/293 框）→ train 234 / val 12，recipe.json 改 Windows 路径
- [2026-08-16 23:03] 新建 conda 环境 locateflow（python 3.10）并安装全部依赖（torch cu130 + ultralytics + transformers + peft + fastapi…）
- [2026-08-16 23:03] 产出 requirements.txt / requirements-dev.txt / requirements.lock.txt / scripts/setup_conda.ps1；文档（README/configs/launcher）改为 conda 优先
- [2026-08-16 23:03] conda 环境验证：关键 import 全通过、CUDA 可用、pytest 17/17；平台服务切换至 conda env（PID 33896, 8768）

---

## Notes

- 事实基线：教师 F1 0.709 / v3 F1 0.766（200 图独立 GT，2026-08-16）；v3 mAP50 0.995（12 图 val，reports/14）
- 编码约定：reports/ 统一 UTF-8（无 BOM），防乱码
- 端口：8767=复核服务（可停止后平台接管）；8768=平台当前验证端口；5173=Vite dev
- 运行时：conda env locateflow（C:\Conda\Envs\locateflow\python.exe）；.venv 已弃用（保留）
- 平台进程：复核服务 PID 15484；平台服务 PID 33896（conda env, 8768）