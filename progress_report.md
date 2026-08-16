# Progress Report

## Task

LocateFlow Annotation Platform（工程落地项目，自 locate_anything 研究项目拆分）：实现参照 PROJECT.md（v1.0 Architecture Baseline），结合研究项目 reports/01–15 事实；建设本地视觉数据闭环平台（Dataset → Annotation → Review → GT → Training → Evaluation → Model → Feedback），并按阶段在 ./reports/ 同步生成 00_xxx~99_xxx 阶段性报告。

---

## Current Status

Running（并行双线：① 200 图人工复核服务已在 127.0.0.1:8767 上线，待用户复核；② P0 平台骨架已交付并在 127.0.0.1:8768 运行验证，测试 17 passed，进入 P1 前待办）

---

## Completed

- 生成 reports/ 阶段报告体系：00 总览与基线、01 架构基线、02 数据治理、03–10 各阶段（P0–P7）、11 迁移与 Golden Workflow、INDEX.md（全部 UTF-8 无 BOM，编码已校验无乱码）
- 启动 200 图复核服务：python http.server 8767（PID 15484）服务 C:\Dev\locate_anything\outputs\elevator_review_test，reviewer.html 与图片均 200
- P0 平台骨架（f0e5b64，60 文件）：仓库骨架 + pyproject.toml + configs + README；app/core（enums/entities/state_machine）；app/storage（manifest/artifact_store/sqlite_index）；app/api FastAPI Control Plane；web/frontend Vite+React+TS 骨架；launcher（ps1/sh）+ setup_env；17 tests passed
- 平台运行验证：127.0.0.1:8768 health=ok、Dashboard 200、注册项目 elevator_two_wheel 成功

---

## In Progress

- 200 图独立测试集人工复核（reviewer.html @ http://127.0.0.1:8767，用户执行中）→ 独立 GT
- P0 收尾：复核完成后平台接管 8767 验收；前端 npm install + build 联调

---

## Next Step

1. 用户完成 200 图复核，生成独立测试 GT（评估 v3 / 教师 / 教师反哺数据）
2. P0 正式验收（8767 接管）后进入 P1 Run Engine（Run 状态机 + Job Scheduler + GPU Lock + Stage Adapter）
3. 注册研究期数据集 Manifest（elevator_tw v1/v3、independent_test_v1）到平台索引

---

## User Requests

- [2026-08-16 22:34] 这是一个从locate anything研究项目中拆分出来的工程落地项目，具体实现参照PROJECT.md，结合locate anything研究项目相关报告和事实。项目需要同步在./reports/下生成阶段性报告，以00_xxx~99_xxx为格式进行排序。注意报告生成可能的乱码。
- [2026-08-16 22:43] 并行处理，给我这边发起相应服务，我来完成人工复核。

---

## Timeline

- [2026-08-16 22:43] 启动 200 图复核服务（127.0.0.1:8767，PID 15484），验证 reviewer.html + 图片 200
- [2026-08-16 22:43] P0 骨架落地：目录/工程文件/app 三层/前端骨架/launcher；venv + pip 安装依赖（网络已放行）
- [2026-08-16 22:43] 测试 17 passed；平台服务 127.0.0.1:8768 运行验证（health/Dashboard/项目注册）
- [2026-08-16 22:43] git init + 首次提交 f0e5b64（60 文件，4960 insertions）

---

## Notes

- 事实基线（研究侧）：教师 F1 0.751（reports/13）；学生 v3 mAP50 0.995 / mAP50-95 0.954（reports/14）；独立测试 200 图一致率 55.2%（reports/15）
- 编码约定：reports/ 下所有报告统一 UTF-8（无 BOM），禁止 GBK/ANSI，防中文乱码
- 端口：8767=复核服务（当前）/平台默认；8768=平台临时验证端口；5173=Vite dev
- 平台进程：复核服务 PID 15484；平台服务 PID 24008（隐藏窗口，8768）