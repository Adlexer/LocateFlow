# Reports Index

项目：LocateFlow Annotation Platform（自 locate_anything 研究项目拆分的工程落地项目）
规则：每份阶段报告落盘时同步更新本索引；一句话结论只写关键产出/结论；状态取值 done / in-progress / pending
编码约定：所有报告统一 UTF-8（无 BOM）写入，禁止 GBK/ANSI；若发现中文乱码或替换符，立即检查写入编码并重写

## 索引

| # | 文件 | 日期 | 阶段/主题 | 一句话结论 | 状态 |
|---|------|------|-----------|-----------|------|
| 00 | [00_overview_and_baseline.md](./00_overview_and_baseline.md) | 2026-08-16 | 项目总览与事实基线 | 定位=本地视觉数据闭环平台；两轮车 2 类域；基线更新=200 图独立 GT 教师 F1 0.709、v3 F1 0.766 | done |
| 01 | [01_architecture_baseline.md](./01_architecture_baseline.md) | 2026-08-16 | 六层架构 / 核心实体 / 调度 | 六层架构冻结：Filesystem=事实源、SQLite=索引；GPU workload 走 Execution Engine；运行时策略=本地 conda、非 WSL（§12 偏差注记） | done |
| 02 | [02_data_governance.md](./02_data_governance.md) | 2026-08-16 | 数据治理 / Manifest / GT | Manifest=数据事实源；Review=Decision Log→GT；GT 与伪标签严格分离；不可变 + SHA256 + 审计 | done |
| 03 | [03_p0_platform_skeleton.md](./03_p0_platform_skeleton.md) | 2026-08-16 | P0 平台骨架 | ✅ 验收达成：8767 可访问；前端 build 联调；研究 scripts+Eagle 迁入自包含；38 tests | done |
| 04 | [04_p1_run_engine.md](./04_p1_run_engine.md) | 2026-08-16 | P1 Run Engine | ✅ 核心落地+真实端到端（iter_0001-0003）；幂等 SKIP；REVIEW/BUILD_GT 已由 P2 接入；训练阶段待 P3 | in-progress |
| 05 | [05_p2_review_platform.md](./05_p2_review_platform.md) | 2026-08-16 | P2 审核平台 | ✅ 平台验收达成：200 图/344 框可完整审核（iter_0003）；Review UI+Decision API+GT Builder 全链路；iter_0002 含人工裁决→GT；45 tests | done |
| 06 | [06_p3_student_training.md](./06_p3_student_training.md) | 2026-08-16 | P3 学生训练 | 平台✅：YOLOTrain/Evaluate Stage + Student Registry；EvaluateStage 复现 v3 mAP50 0.995；训练→评估链路 iter_0006→0007；全量复训待长任务 | in-progress |
| 07 | [07_p4_teacher_feedback.md](./07_p4_teacher_feedback.md) | 2026-08-16 | P4 教师反馈 | 平台✅：Feedback/Train Stage + Teacher Registry + Regression Gate；iter_0008 数据+iter_0009 LoRA 3steps；生命周期验证；真实回归评估待跑 | in-progress |
| 08 | [08_p5_convergence_engine.md](./08_p5_convergence_engine.md) | 2026-08-16 | P5 收敛引擎 | 平台✅：收敛计算器+自动报告（reports/platform/）；真实 runs→NOT_CONVERGED（一致率 46.7%~55.2%）；62 tests；看板深化待 P7 | in-progress |
| 09 | [09_p6_agent_integration.md](./09_p6_agent_integration.md) | 2026-08-16 | P6 Agent 集成 | ✅ 交付：SKILL.md（API 客户端硬规则+命令表）+ lf_client.py；实测通过；Agent 不直接改 Artifact | done |
| 10 | [10_p7_production_baseline.md](./10_p7_production_baseline.md) | 2026-08-16 | P7 生产基线 | ✅ **v1.0.0 发布**：17 项能力✅、§6.3 E2E PASS、§6.4 复现 v3 mAP50 0.995、验收 A–F 满足 | done |
| 11 | [11_migration_and_golden_workflow.md](./11_migration_and_golden_workflow.md) | 2026-08-16 | 迁移与 Golden Workflow | 立即任务✅：复核→独立 GT→评估→反哺数据；P1 真实端到端 iter_0001 ✅；LoRA v1 待小步验证 | in-progress |
| 12 | [12_runtime_strategy_wsl.md](./12_runtime_strategy_wsl.md) | 2026-08-16 | 运行时策略：WSL 优先 + 回退 | 评估收益（研究对齐/deepspeed/flash-attn）与风险（双环境//mnt/c/GPU 锁）；决策 WSL 优先 auto 回退；WSL envs 复用+新建，runtime.py 落地 | done |
| 13 | [13_web_ui_console.md](./13_web_ui_console.md) | 2026-08-17 | 最终 Web UI：全流程闭环控制台 | 10 页面+审核工作台按 §1.29–1.31 落地（AntD+hash 路由）；Run Console 动作/Logs/Artifacts/Metrics；Review 缩放/图层/快捷键/全套决策；后端+14 端点；67 tests；浏览器级验证 | done |
| 14 | [14_ui_bugfix_and_stage_chain_guard.md](./14_ui_bugfix_and_stage_chain_guard.md) | 2026-08-17 | UI 修复：画框缺失 + Runs 链路守卫 + 收缩溢出 | Review 画框根因=px() 少返 2 元素→strokeRect NaN；后端链路校验（乱序/缺前置 422 + allow_loose_chain 逃生舱）；中文标签/流程图/实时告警；Sider 折叠 logo 修复；73 tests | done |
| 15 | [15_data_loop_closure.md](./15_data_loop_closure.md) | 2026-08-17 | 数据闭环：数据集选择器 + GT 反哺 + 自动接线 + config 模板 | Runs 选数据集自动填版本+路径；BUILD_GT 一键反哺注册数据集版本（parent 血缘）；YOLO_TRAIN 缺 data_yaml 自动用 GT；4 套任务 config 模板免手填；data_root/data.yaml 迁移；75 tests | done |

## 维护规则

- 编号按阶段顺序递增；文件名 `NN_<slug>.md`
- 每份报告落盘时在此新增/更新一行，并同步更新根目录 progress_report.md / result_report.md
- 一句话结论保持一行，突出可验证的产出或结论
- 编码：UTF-8（无 BOM）写入，不引入 GBK/ANSI 编码内容；乱码即重写

## 与研究项目映射

- 工程侧阶段报告（本目录）依赖研究侧事实：`C:\Dev\locate_anything\reports\01–15 + INDEX.md`
- 关键交叉引用：基线（locate_anything/15）、架构（/10）、YOLO（/09、/14）、复核（/12、/13、/15）、LoRA（/05、/06、/15）


