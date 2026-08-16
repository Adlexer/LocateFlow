# 14 UI 修复：Review 画框缺失 + Runs 链路校验与引导 + 菜单收缩溢出

- 日期：2026-08-17
- 触发：用户实测反馈三个问题——(1) Review 只有标签没有检测框；(2) Runs 的 stages 多选是否合理、乱勾选边界未测、建议加中文注释与流程图/提示；(3) 页面变窄时菜单栏收缩为图标，但标题过长溢出。
- 状态：done（73 pytest 全绿；浏览器像素级验证通过）

---

## 0. 结论（TL;DR）

1. **Review 画框 bug 根因**：`px()` 坐标转换函数只返回 `[x, y]` 两个元素，而 `drawBox()` 解构 4 个元素（`x1,y1,x2,y2`）→ `x2/y2 = undefined` → `strokeRect(x1, y1, NaN, NaN)` 画不出框线；标签（label）只取前两个元素所以正常。修复 `px()` 返回 4 元素；同步修正 web-ui-design skill 参考片段里的同款 bug。
2. **Runs 链路合理性**：多选本身合理（支持任意有序子集，如仅 EVALUATE 或 SAMPLE→BUILD_GT），但**乱序/缺前置**此前会以运行时 KeyError 失败。现在后端新增 `_validate_stage_chain`：乱序永远 422 拒绝；缺前置 422 拒绝（除非 config 提供产出 key 或显式 `allow_loose_chain: true`）。UI 加中文标签、链路流程图、实时前置告警、提交拦截。
3. **菜单收缩溢出**：Sider 折叠为图标时 logo 长文本溢出；改为受控 `collapsed` 状态，折叠时 logo 显示 "LF"，Header 标题加省略号（ellipsis）。
4. 验证：新增 6 个测试（乱序 422、缺前置 422、config 兜底、合法子集、服务层+API 层）；73 全绿；浏览器实测画框像素（教师框绿线 237→4139px 全幅、YOLO 橙框 1646→4356px）、Runs 交互、900px 收缩无溢出。

---

## 1. Review 画框缺失（问题 1）

**现象**：检测框只有标签，没有框线。

**定位过程**（headless Edge 实测）：
- 像素扫描：绿色/橙色像素 bbox 只在 x8-81×y4-21（标签块），整幅无框线像素。
- 正确 instrument `strokeRect`：`strokeRect(8, 22.32, NaN, NaN)` —— 宽高为 NaN。

**根因**：
```ts
// 旧：只返回 2 个元素
const px = (v) => [v[0] * canvas.width, v[1] * canvas.height];
// drawBox 解构 4 个元素 → x2/y2 = undefined → NaN
const [x1, y1, x2, y2] = px(xyxy);
ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);   // 宽高 NaN → 无可见框线
```
标签函数只解构前两个元素，所以标签正常——这正是"只有标签没有框"的机制解释。

**修复**：
```ts
const px = (v) => [v[0]*w, v[1]*h, v[2]*w, v[3]*h];
```
同步修正 `web-ui-design/references/antd_quickstart.md` 里同款错误片段（避免 skill 传播 bug）。

**验证**：教师框（accept=绿）像素 237→4139，bbox 横跨 x6-751、y4-359（全幅框线）；YOLO 橙框 1646→4356（虚线框）。

## 2. Runs 链路校验与引导（问题 2）

**结论**：多选合理，但必须有序 + 前置满足。设计决策：

| 层级 | 行为 |
|---|---|
| 后端 `_validate_stage_chain` | 乱序（非规范顺序子序列）→ 422 硬拒绝；缺前置阶段 → 422（config 提供产出 key 可豁免）；`config.allow_loose_chain: true` 显式跳过前置校验（高级场景，如复用已存在 crosscheck 产物的单独 REVIEW） |
| 前端 | 复选框按规范顺序固定排列（勾选即有序子集）；每阶段中文注释；链路流程图（箭头串联）；实时告警：默认"链路完整"，缺前置显示"阶段链路不完整"并列出缺项；创建按钮在缺前置且未开逃生舱时拦截并提示 |
| 文档 | config 输入框 extra 提示：EVALUATE/YOLO_TRAIN 需 model/data_yaml；TEACHER_TRAIN 需 recipe_path 或先跑 TEACHER_FEEDBACK |

**阶段前置表**（与后端一致）：TEACHER_ANNOTATE←SAMPLE；CROSSCHECK←SAMPLE；REVIEW←CROSSCHECK；BUILD_GT←REVIEW；TEACHER_FEEDBACK←BUILD_GT；TEACHER_TRAIN←TEACHER_FEEDBACK。REVIEW/BUILD_GT 无 config 兜底（读取 run 本地产物 worksheet/manifest/decisions）。

**验证**：UI 取消勾选 SAMPLE → 实时告警"需要前置 SAMPLE"；点创建 → 拦截（runs 数量不变）；API 乱序 [BUILD_GT, SAMPLE] → 422"乱序"；[REVIEW] 单独 → 422"需要前置阶段 CROSSCHECK"；[EVALUATE] 单独 → 201。

## 3. 菜单收缩溢出（问题 3）

- 根因：`Layout.Sider` 折叠为 80px 图标栏时，logo 区块（"LocateFlow / Annotation Platform"）仍渲染完整文本，超出窄栏。
- 修复：受控 `collapsed` 状态；折叠时 logo 显示 "LF"；Header 标题包一层 `flex:1; min-width:0` + `Typography.Title ellipsis`，窄屏省略不溢出。
- 验证：900px 视口下 Sider 折叠为 80px、logo 显示 "LF"、scrollWidth==clientWidth（无溢出）。

## 4. 测试与编码

- 新增 6 测试：`test_stage_chain_rejects_reorder` / `_missing_prereq` / `_config_fallback_ok` / `_valid_subsets_ok`（服务层）+ `test_create_run_rejects_reordered_stages_422` / `_missing_prereq_422`（API 层）。
- 全量 `pytest -q` → **73 passed**。
- 前端 `npm run build` 严格 TS 编译通过；浏览器级验证无 pageerror（favicon 404 除外）。
- 本报告与源码均 UTF-8 无 BOM。

## 5. 诚实边界

- REVIEW/BUILD_GT 无 config 兜底：它们读 run 本地产物（worksheet/manifest/decisions），前置阶段必须在同 run 内执行（或用户自行放置产物 + `allow_loose_chain: true`）。
- `allow_loose_chain` 是显式逃生舱，UI 默认不开启；乱序在任何情况下都被拒绝（不提供逃生舱）。
- 清理了验证过程中创建的测试 run（iter_0014），runs 回到 13 条。
