# 03 Phase P0 —— Platform Skeleton（平台骨架）

- 日期：2026-08-16
- 承接：报告 01/02（架构与数据治理基准）
- 定位：PROJECT.md §7 P0；打通"浏览器可访问"的第一块里程碑
- 状态：done（2026-08-16 验收达成：127.0.0.1:8767 可访问，前端构建联调完成）

---

## 0. 结论（TL;DR）

1. P0 目标：建立 `app/`、`web/`、storage 骨架，跑通 FastAPI + React + SQLite + launcher，验收 = **localhost:8767 可访问**。
2. 端口 8767 与研究期复核器端口一致（reports/15 曾用 8767 服务 reviewer.html），语义上衔接"审核入口"。
3. 本阶段不接 GPU workload，只搭 Control Plane + Storage + UI 空壳，为 P1 注入 Run Engine 做准备。

---

## 1. 目标

把 PROJECT.md 六层架构（报告 01）落地为可运行的仓库骨架，让 Web UI 能展示 Dashboard/Projects/Datasets 等页面框架，后端能建库建表，launcher 一键启动。

## 2. 产物（PROJECT.md §7 P0）

- `app/core/`：Domain 实体与规则（不依赖 FastAPI/React/shell/Agent/Ultralytics/LocateAnything）
- `app/storage/`：Artifact Store 目录骨架 + SQLite 索引层（reindex 可重建）
- `app/api/`：FastAPI + Pydantic 的 Control Plane 骨架（projects/datasets 等只读占位）
- `web/frontend/`：React + TypeScript + Vite 页面框架（Dashboard/Projects/Datasets/Runs/Review/Training/Models/Evaluation/Reports/Settings）
- `configs/`、`data/`、`models/`、`runs/`、`reports/`、`tests/`、`pyproject.toml`、`run_platform.sh`（代码布局见 PROJECT.md §1.40）
- launcher：一键拉起后端 + 前端 + SQLite

## 3. 验收标准

- 浏览器访问 `http://127.0.0.1:8767` 可打开 Dashboard；
- SQLite 初始化、Artifact Store 目录骨架生成、reindex 自检通过；
- 平台自身环境 `locateflow` 不依赖 torch/transformers/ultralytics（§2.2）。

## 4. 设计要点

- 默认只监听 127.0.0.1（§4 安全约束），不监听 0.0.0.0。
- Filesystem = Source of Truth；本阶段即可建立 `data/manifests/`、`runs/`、`index/locateflow.sqlite` 骨架（报告 02 §4）。
- 页面先静态占位，不接真实数据；Dataset Manifest 的 JSON Schema 先落地为 Pydantic 模型与单测。
- 技术栈：Backend FastAPI + Pydantic；Frontend React + TypeScript + Vite（§1.29）。

## 5. 研究侧事实（衔接点）

- 研究期复核器即"本地 HTTP + 浏览器"模式（`start_review_server.bat`，127.0.0.1:8767），P0 的 launcher 沿用该心智模型，但升级为平台服务而非静态文件服务器。
- 研究期数据资产（elevator_sample_tw / tw2k / elevator_test_pool 等）在 P0 只做"目录登记"，不迁移数据实体（报告 02 §9）。

## 6. 风险与权衡

1. 前端框架选择（Vite + React）工程量大于轻量方案，但满足长期 UI 扩展（Review UI 需要复杂交互）；权衡后按 PROJECT.md 固定。
2. launcher 需同时管理 Windows 侧（浏览器）与 WSL 侧（GPU）两个进程域，P0 先在 Windows 侧跑通纯平台服务，WSL 侧留接口。
3. SQLite 索引先行可能"过度设计"，但 reindex 自检成本低，值得在 P0 固化（防止后期依赖数据库当事实源）。

## 7. 下一步（进入 P1 前）

- [ ] `app/storage` + `app/api` 骨架与单元测试（Manifest/Version/Artifact）
- [ ] 前端页面框架 + 路由
- [ ] launcher 脚本与 8767 验收
- [ ] 与 Golden Workflow（报告 11）对齐：P0 验收数据 = 真实两轮车闭环，不造 dummy

## 8. 关联

- PROJECT.md：§1.2、§1.27、§1.29、§1.40、§2、§4、§7 P0
- 研究报告：locate_anything reports/15（8767 复核器先例）
## 12. 当前进度（2026-08-16 首轮交付）

- ✅ 仓库骨架：git init + 首次提交 `f0e5b64`（60 文件）；目录布局按 PROJECT.md §1.40；.gitignore（数据/模型/run/索引不入库）
- ✅ 工程文件：pyproject.toml（fastapi/uvicorn/pydantic + dev: pytest/httpx）、configs/locateflow.yaml、README.md
- ✅ app/core（Layer 0，纯 Python）：enums.py（RunState/StageName/SourceType/DecisionType/ReasonType/ModelState/JobState）、entities.py（Project/Run/Model/GT/Decision…）、state_machine.py（§1.11 状态机）
- ✅ app/storage（Layer 1）：manifest.py（Manifest Schema v1.0，bbox 归一化校验）、artifact_store.py（布局 + 不可变版本 + SHA256）、sqlite_index.py（索引 + reindex）
- ✅ app/api（Layer 3）：FastAPI Control Plane——`/api/health`、`/api/projects`(GET/POST)、`/api/datasets`(GET/POST)、`/` Dashboard 占位
- ✅ web/frontend：Vite + React + TS 源码骨架（src/App.tsx 调 /api；npm install 后 dev/build）
- ✅ launcher：run_platform.ps1（Windows）、run_platform.sh（WSL）、scripts/setup_env.{ps1,sh}（venv 隔离，不装 torch/transformers/ultralytics）
- ✅ 测试：17 passed（manifest / artifact_store / state_machine / api）
- ✅ 运行验证：平台服务已在 127.0.0.1:8768 运行（8767 被复核服务占用）；health=ok、Dashboard 200、注册项目 elevator_two_wheel 成功

### 待办（进入 P1 前）

- [ ] P0 正式验收：复核完成后平台接管 8767（`run_platform.ps1` 默认端口）
- [ ] 前端 `npm install && npm run build` 联调（需网络；不阻塞 P1）
- [ ] 注册研究期数据集 Manifest（elevator_tw v1/v3、independent_test_v1）到平台索引

### 说明

- 端口冲突处理：复核服务（research reviewer）占用 8767；平台默认 8767，临时用 `-Port 8768` 或 `LF_PORT=8768` 避开，复核完成后平台接管 8767（与 P0 验收一致）。
---

## 13. 验收达成（2026-08-16）

- ✅ **localhost:8767 可访问**：平台已接管 8767（复核服务停止），health/Dashboard/API 正常
- ✅ 前端：npm install + build（Vite+React+TS），Dashboard 含 Projects/Datasets/Runs；静态资产由 FastAPI 托管
- ✅ 自包含：研究 scripts（annotation/elevator/loop/yolo/train/eval/infer，75 文件）+ Eagle/Embodied（教师运行时源码，4.1MB）迁移入仓
- ✅ 测试 38 passed
- P0 全部产物达成 → 进入 P1（见 reports/04）