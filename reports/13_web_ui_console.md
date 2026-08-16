# 13 最终 Web UI：全流程闭环控制台（PROJECT.md §1.29–1.31）

- 日期：2026-08-17
- 触发：用户反馈"UI 上只看到 Dashboard 存在，对于全流程的闭环没有对应的 UI 操作吗？"；要求重新审阅 PROJECT.md 的 UI 功能设计后再实现
- 定位：v1.0.0 发布后的 Web UI 收官——把 Dashboard 之外的 Projects / Datasets / Runs / Review / Training / Models / Evaluation / Reports / Settings 全部落到可操作的页面，形成完整闭环
- 状态：done（已 build + 浏览器级验证；67 pytest 全绿）

---

## 0. 结论（TL;DR）

1. **10 个页面 + 1 个审核工作台全部落地**（对照 §1.29）：Dashboard / Projects(+Detail) / Datasets(+Detail) / Runs(+Detail) / Review / Training / Models / Evaluation / Reports / Settings。
2. **技术选型**：React + TypeScript + Vite（保持 §1.29 既定栈），UI 组件用 **Ant Design v6**（企业级/数据密集/中文生态，适合本项目）；路由用 **hash 路由**（#/runs/{id}），因为后端把 /runs 以 StaticFiles 暴露（run artifacts），history 路由会与静态目录冲突。
3. **Review UI 按 §1.30 完整实现**：zoom、bbox 叠加、Teacher/YOLO/GT 三层开关、上一张/下一张、键盘快捷键、保留/类别错/删除/新增/修改/合并/拆分/空图/跳过、自动标记（class mismatch / teacher only / student only / low IoU）。
4. **Run Console 按 §1.31 实现**：Run ID / Dataset / Teacher / Student / Current Stage / State / Progress / GPU / Memory / Logs / Artifacts / Metrics / Report；Start / Pause / Resume / Retry / Cancel / Rollback 动作按钮按状态机可用性启停。
5. **后端补齐 14 个端点**：run 控制（cancel/retry/rollback/pause/resume）、run logs/artifacts/metrics、settings、project/dataset 详情、review 决策扩展（skip/empty_image/add 带 class）。
6. **验证**：全部页面浏览器级渲染无 console error；hash 导航、键盘、缩放、图层切换实测通过；新增 5 个后端测试，67 全绿。

---

## 1. 背景与需求

- 用户原始反馈："在 UI 上面，我只看到 dashboard 存在。对于全流程的闭环没有对应的 UI 操作吗？"
- 根因：此前 App.tsx 只有一个原生 HTML Dashboard（健康检查 + 列表 + 一个粗糙的 /review 入口），没有项目/数据集/模型/报告的增删改查，没有 Run 控制台，没有完整的审核交互。
- 要求：启动最终 UI 设计前先审阅 PROJECT.md 的 Web UI 规范（§1.29 页面架构、§1.30 Review UI、§1.31 Run Console、§1.32 API），可联网检索 UI 设计参考与 skill。
- 检索结论：没有面向"项目级 UI 实现"的现成 skill（visualize skill 明确用于会话内可视化，不用于项目页面改造）；Ant Design 是面向企业级/数据密集/中文界面的主流选择，审核交互模式参考 Roboflow / Supervisely（左侧画布 + 右侧裁决列表 + 图层开关 + 快捷键）。

## 2. UI 架构决策

| 决策点 | 选择 | 理由 / 权衡 |
|---|---|---|
| 组件库 | Ant Design v6 + @ant-design/icons | 企业级表格/表单/布局齐全；中文 locale 开箱即用；与数据密集型控制台匹配 |
| 路由 | hash 路由（自研 useHashRoute，约 30 行） | 后端将 /runs 挂为 StaticFiles（artifacts），history 路由刷新会 404；hash 零服务器配合 |
| 布局 | AntD Layout + 深色 Sider 菜单 + 白色内容区 | 10 个一级入口，侧边导航优于顶部 tab |
| 状态 | 各页自持 fetch + antd App.useApp（message/modal） | 本地单用户工具，无全局 store 需求；避免引入 redux/react-query 依赖 |
| 页面容器 | 每页独立组件，App.tsx 只做路由分发 | 职责单一、可单独测试 |

## 3. 页面与闭环映射（§1.29）

| 页面 | 路由 | 主要能力 | 闭环角色 |
|---|---|---|---|
| Dashboard | #/ | 统计卡（Runs/Models/Datasets/收敛）、快捷操作、最新 Runs、模型状态 | 入口/总览 |
| Projects | #/projects (+ #/projects/{id}) | 创建项目、类别定义、关联 datasets/runs | 类别边界 |
| Datasets | #/datasets (+ #/datasets/{id}) | 注册版本（manifest/SHA256）、版本链、使用 Run | 数据事实源 |
| Runs | #/runs | 新建 Run（stages 勾选 + config JSON）、列表、启动/继续/取消/重试/回滚、审核入口 | 闭环起点/调度 |
| Run Detail | #/runs/{id} | §1.31 Run Console（见 §4） | 监控/控制 |
| Review | #/review (+ #/review/{runId}) | 审核 hub + §1.30 审核工作台（见 §5） | 人工门控 |
| Training | #/training | 含训练阶段(YOLO_TRAIN/TEACHER_TRAIN)的 Runs + TRAINING/CANDIDATE 模型 | 训练视图 |
| Models | #/models | 注册、promote/rollback/reject、教师回归门（PASS/FAIL 记录） | 模型生命周期 |
| Evaluation | #/evaluation | 已评估 Run 的 mAP50/mAP50-95/P/R + 模型指标 | 评估视图 |
| Reports | #/reports | 重新生成 + 查看 progress/result/INDEX | 自动报告 |
| Settings | #/settings | 运行环境（python/OS/workspace/运行时后端/WSL 状态） | 环境诊断 |

## 4. Run Console（§1.31 对照）

| §1.31 要求 | 实现 |
|---|---|
| Run ID / Dataset / Teacher / Student | Descriptions 元信息区 |
| Current Stage / State / Progress | 阶段表标记 current + Tag + Progress 条（已完成阶段数/总数） |
| GPU / Memory | 明确标注"GPU=scheduler 全局锁（§1.15）"、"Memory=按 stage 运行时分配"（平台不持有 per-run GPU/Mem 计数器，不做伪数据） |
| Logs | GET /api/runs/{id}/logs：日志文件选择 + 尾部 6KB 预览 |
| Artifacts | GET /api/runs/{id}/artifacts：文件树，支持"打开 ↗"（/runs/{id}/artifacts/... 静态直达） |
| Metrics | GET /api/runs/{id}/metrics：metrics/*.json 展示 + 阶段指标摘要 |
| Report | 跳转 Reports 页（平台自动报告） |
| Start / Resume | POST /api/runs/{id}/start（resume 同语义，另加 /resume 别名端点） |
| Pause | POST /api/runs/{id}/pause：诚实实现——同步执行器无法中断 RUNNING 中阶段；审核门控（WAITING_REVIEW/REVIEWING）即自然暂停点，其余状态返回 409 并说明原因 |
| Retry | POST /api/runs/{id}/retry：FAILED → QUEUED（状态机原生允许） |
| Cancel | POST /api/runs/{id}/cancel：CREATED..EVALUATING 均可 → CANCELLED |
| Rollback | POST /api/runs/{id}/rollback：FAILED → ROLLED_BACK |

## 5. Review UI（§1.30 对照）

| §1.30 要求 | 实现 |
|---|---|
| image zoom | 按钮 +/－/100% + 滚轮缩放（0.25×–4×），画布按缩放重绘 |
| bbox overlay | Canvas 归一化坐标叠加（蓝=电瓶车 红=自行车 橙虚线=YOLO 绿=GT） |
| Teacher layer / YOLO layer / GT layer | 三个独立开关，可组合显隐 |
| next / previous | 按钮 + ←/→ 快捷键 |
| keyboard shortcuts | A=保留 D=删除 W=类别错 S=跳过 M=修改 E=空图 N=添加框 +/-/= 缩放 0=复位 Esc=取消；输入框聚焦时自动忽略 |
| accept teacher | 保留（accept） |
| accept YOLO | YOLO 框列表"接受为 GT"（以 add 决策写入，带 class + IoU 展示） |
| modify | 弹窗改类别 + 改坐标 → 删旧框 + 新增框（两步决策，后端无 modify 原语） |
| delete | delete |
| add | 拖拽画框 → 弹窗选类别 → add 决策（后端支持 class 字段） |
| merge | 勾选 ≥2 教师框 → 合并为包围盒（删各框 + add union，类可选） |
| split | 勾选 1 框 → 纵向拆为两个（删原框 + add 两半） |
| empty image | 一键删除本图全部教师框并记录 empty_images |
| skip | 单框 skip（不计入已审）+ 跳过本图（依次 skip 全部待审框） |
| 自动标记 | 图级 P0–P3 优先级 badge；框级 class mismatch / teacher only；YOLO 框 low IoU(<0.35) → student only；fragmentation 预留（crosscheck 当前不产出该 verdict） |

## 6. 后端补齐（新增端点）

- POST /api/runs/{id}/cancel|retry|rollback|pause|resume（状态机校验，非法转换返回 409 带真实原因）
- GET /api/runs/{id}/logs|artifacts|metrics（run_id 正则白名单防穿越）
- GET /api/settings（python/OS/workspace/运行时后端/WSL 可用性/目录）
- GET /api/projects/{id}、GET /api/datasets/{id}（详情 + 关联数据）
- Review 决策扩展：skip、empty_image（记录 empty_images）、add 支持 class 字段；apply_review.py 读取 missing.class（默认 electric scooter，向后兼容）
- RunService 新增 transition(run_id, target)（状态机复用，单点校验）

## 7. 验证（2026-08-17 实测）

- **构建**：npm run build（tsc -b 严格模式 + vite build）干净通过；产物 dist/ 由 FastAPI 静态服务。
- **后端**：pytest -q → **67 passed**（新增 5：skip/empty_image/add-class 决策、run 控制动作、logs/artifacts/metrics/settings 端点）。
- **浏览器级**（Edge headless 实测）：14 个路由全部渲染且无 console error；hash 菜单/行内导航无刷新切换；Review 画布渲染（800×360 → zoom+ 960×719）、图层开关、添加框模式、←/→ 切图、zoom 均实测通过；Run Detail 的 Logs/Artifacts/Metrics/Report 四个 tab 正常取数。
- **编码**：本报告与前端源码均 UTF-8 无 BOM 写入；人工抽查无替换符/锟斤拷。

## 8. 诚实边界（Facts vs Limits）

1. **Pause 语义**：同步执行器不支持 RUNNING 中阶段中断——UI 不伪装"暂停成功"，WAITING_REVIEW 门控是唯一自然暂停点，其余返回 409 说明。
2. **Merge/Split/Modify 为组合决策**：后端原语只有 accept/delete/wrong_class/add/skip/empty_image；merge/split/modify 在 UI 层拆成"删旧+新增"序列，语义等价但非原子。
3. **Add 类别**：新增框类别随 add.class 写入（GT 建链时生效）；未带 class 时默认 electric scooter（apply_review 兼容逻辑）。
4. **GPU/Memory 数值**：平台不采集 per-run GPU 占用数值，UI 明确标注机制而非伪造数字。
5. **fragmentation 自动标记**：crosscheck 当前只产出 class_mismatch/teacher_only/yolo_only/agree + IoU，不产出 fragmentation；UI 预留了该 badge 的渲染路径。
6. **Review 实测范围**：决策 API 的行为（含新决策类型）由 67 个单元/API 测试覆盖；UI 交互以 DOM/浏览器级验证为准，未在真实 run 上重复提交（避免污染已完成审核数据）。

## 9. 后续（非阻塞）

- 教师 LoRA 正式 150 steps（GT 累积后）→ 收敛推进
- 可选：Review 画布选区级 merge/split（目前为列表勾选）
- 可选：per-run GPU 占用采集（nvidia-smi 周期快照 → Run Console 曲线）
