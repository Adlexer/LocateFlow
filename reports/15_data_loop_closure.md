# 15 数据闭环：数据集选择器 + GT 反哺 + YOLO_TRAIN 自动接线 + 任务 config 模板

- 日期：2026-08-17
- 触发：用户确认三项改进（1 Runs 表单加数据集选择器；2 BUILD_GT 后一键反哺注册数据集版本；3 YOLO_TRAIN 缺 data_yaml 时自动用 run 内 GT），并追加需求：config 默认值需按任务类型预置模板，用户不应手填 config。
- 状态：done（75 pytest 全绿；浏览器级验证通过）

---

## 0. 结论（TL;DR）

1. **数据集选择器（Q3 解决）**：Runs 新建表单新增"已注册数据集"下拉，选中后自动填 `dataset_version`，并按任务类型把 `data_root` 写入 config（完整链路→source_dir；训练/评估→data_yaml；教师→gt_dir）。
2. **GT 反哺（Q2 解决）**：Run Detail 对含 BUILD_GT 的 run 提供"注册为数据集（反哺）"按钮——把 `runs/<id>/artifacts/gt/` 扫描成带图像清单+标注的 manifest，注册为新数据集版本（自动继承 parent 血缘），下游训练/评估可直接引用。
3. **自动接线（Q3 深化）**：BUILD_GT 额外生成 `gt_dir/data.yaml`；YOLO_TRAIN 在 config 缺 `data_yaml` 时自动使用 run 内 GT 的 data.yaml（config 显式给定则优先）。
4. **config 模板（新需求）**：Runs 页按任务类型（完整采样链路 / 单独训练 / 单独评估 / 教师反馈+训练 / 自定义）预置 config JSON + stages，切换即载入，用户无需手填；数据集选择再自动改写对应路径键。
5. 迁移：为 5 个既有 manifest 补 `data_root`（依据 reports/02 权威映射）；为既有 GT 目录（iter_0002/0012）回填 `data.yaml`。

## 1. 数据集选择器（Q3：Runs 传入注册 Datasets）

- 后端：`DatasetManifest` 新增 `data_root`（数据目录绝对路径）；`GET /api/datasets` 从 manifest 读取并返回 `data_root`。
- 前端 Runs 表单：
  - 数据集下拉（`dataset_id/version · purpose · data_root`）→ 选中写入 `dataset_version`（随 `POST /api/runs` 提交）。
  - 按当前任务类型把 `data_root` 写入 config 对应键：完整链路→`source_dir`；训练/评估→`data_yaml`（`data_root/data.yaml`）；教师→`gt_dir`。
  - 未登记 `data_root` 的数据集给出明确警告，不静默改写。
- 效果：从"约定式对应"（用户手填路径）变为"选择式对应"（选数据集即填路径+版本）。

## 2. GT 反哺（Q2：review 后数据集反哺）

- 新端点 `POST /api/runs/{id}/promote-gt`（body: dataset_id/version/purpose/parent）：
  - 校验 run 存在且 `artifacts/gt/` 存在（已跑 BUILD_GT）。
  - 扫描 GT 目录：图像 + 对应 YOLO `.txt` → `ImageEntry`（含 PIL 尺寸、`source=human`、归一化 bbox）+ `gt_summary` 统计。
  - `parent`：显式传入，或由 `run.dataset_version` 匹配已注册数据集自动继承（如 `elevator_tw_v3` → parent=elevator_tw/v3）。
  - 写入 `data/manifests/<id>/<version>.json` + 更新索引。
- UI：Run Detail 对 `BUILD_GT.status=EXECUTED` 的 run 显示"注册为数据集（反哺）"按钮，弹窗默认 `dataset_id=<来源>_gt`、`version=v1`、`purpose=gt_training`。
- 效果：审核后 GT 从"run 内不可变产物"升级为"可复用的版本化数据集"（tw_hgt 模式的自动化）。

## 3. YOLO_TRAIN 自动接线

- `build_gt.py`：apply_review 成功后额外写 `gt_dir/data.yaml`（path/train/val/nc/names；train=val=gt_dir 的冒烟语义，正式训练可显式给 data_yaml）。
- `yolo_train.py`：新增 `resolve_data_yaml(inputs)`——config 缺 `data_yaml` 时回退到 `gt_dir/data.yaml`；两者皆无则抛清晰错误（提示先跑 BUILD_GT）。
- 效果：`SAMPLE…BUILD_GT→YOLO_TRAIN` 链路无需手填 data_yaml 即可跑通。

## 4. 任务 config 模板（新需求）

Runs 页新增"任务类型" Segmented，切换即载入 stages + config 模板：

| 任务类型 | stages | config 模板要点 |
|---|---|---|
| 完整采样链路 | SAMPLE..BUILD_GT | source_dir=elevator_test_pool, count=10, seed=7 |
| 单独训练 | YOLO_TRAIN | data_yaml=tw2k/data.yaml, weights=tw_run_v3, epochs=2(冒烟), imgsz=640, batch=16 |
| 单独评估 | EVALUATE | model=tw_run_v3/best.pt, data_yaml=tw2k/data.yaml, imgsz=640 |
| 教师反馈+训练 | TEACHER_FEEDBACK, TEACHER_TRAIN | gt_dir=tw_hgt, holdout=12, steps=3(冒烟, 正式150) |
| 自定义 | 保持现状 | 不自动改写 |

每个模板带说明 Alert（含"冒烟值 vs 正式值"提示）；选数据集再按任务类型改写路径键。用户完全不需要手填 config。

## 5. 迁移

- 5 个既有 manifest 补 `data_root`（reports/02 权威映射）：elevator_tw v1→elevator_sample_tw、v2→yolo_detect_tw_v2、v3→yolo_detect_tw2k、independent_test v1→elevator_test_gt、tw_hgt v1→tw_hgt。
- 既有 GT 目录回填 `data.yaml`（iter_0002 / iter_0012），使旧 GT 也可直接训练/反哺。

## 6. 验证（2026-08-17 实测）

- 后端：新增测试 `test_promote_gt_registers_dataset_version`（1 图 2 框、parent 自动继承、manifest 落盘、images 清单）、`test_yolo_train_resolve_data_yaml_defaults_to_gt`（config 优先 / gt 回退 / 双缺报错）→ **75 passed**。
- 浏览器级：任务类型切换载入对应模板（单独训练→data_yaml/epochs/weights）；选数据集 elevator_tw/v3 → config.data_yaml 自动改写为 yolo_detect_tw2k/data.yaml；Run Detail iter_0012 反哺弹窗默认 `elevator_tw_independent_test_gt/v1`、iter_0006（无 GT）无按钮；Datasets 页显示 Data root；无 pageerror。

## 7. 诚实边界

- BUILD_GT 的 `data.yaml` 为 `train=val=gt_dir` 的冒烟语义（不切分）；正式训练请显式提供 data_yaml 指向带 train/val 的数据集。
- 反哺注册的数据集 `images` 指向 run 内 GT 目录（`runs/<id>/artifacts/gt`），不复制数据；run 目录删除则该数据集失效（符合"Filesystem=事实源"）。
- `promote-gt` 的 parent 自动继承依赖 run.dataset_version 与已注册数据集命名一致（`<id>_<version>`）；不一致则 parent=null（可弹窗手动指定）。
