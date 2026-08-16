# 02 数据治理（Dataset / Manifest / Review / GT / 审计）

- 日期：2026-08-16
- 承接：报告 01（架构基线）
- 定位：把 PROJECT.md §1.4–1.9、§3 数据治理、§5 回滚落盘为数据层设计基准
- 状态：done（数据治理规范已冻结）

---

## 0. 结论（TL;DR）

1. **Dataset Manifest 是数据事实源**：`datasets/manifests/<dataset_id>/<version>.json`，记录 image identity / source / annotation provenance / model version / review status / dataset version / parent version。
2. **Review 不直接改原始标注**：Original Annotation + Decision Log → Resolved Annotation → Ground Truth；所有人工作业可审计。
3. **GT 与 Teacher/Student 标签严格分离**：Teacher 伪标签不得自动升级为 GT；只有 human reviewed 或明确批准的高置信规则可进 GT。
4. 不可变原则：Dataset Version / 独立测试集 / GT / Model / Run / Evaluation / Export 一旦完成不得原地修改，修改必须建新版本。

---

## 1. Dataset 模型（§1.4–1.5）

```text
Dataset
 └── DatasetVersion
```

示例：`elevator_tw` → v1 / v2 / v3 / independent_test_v1。

**禁止**继续使用研究期名称作为新系统实体：`detect_v2`、`tw2k`、`yolo_detect_tw`。历史目录保留，但必须通过 Manifest 注册。

Manifest 核心字段：

```json
{
  "schema_version": "1.0",
  "dataset_id": "elevator_tw",
  "version": "v3",
  "project_id": "elevator_two_wheel",
  "parent": { "dataset_id": "elevator_tw", "version": "v2" },
  "purpose": "training",
  "classes": [ { "id": 0, "name": "scooter" }, { "id": 1, "name": "bicycle" } ],
  "images": [ {
    "id": "sha256:...", "path": "C:/Data/...", "width": 1920, "height": 1080,
    "annotations": [ { "id": "ann_000001", "source": "human", "model_version": null, "class_id": 0, "bbox": [0.1, 0.2, 0.3, 0.4] } ]
  } ]
}
```

## 2. Annotation Provenance（§1.6）

每个 annotation 可追溯：Annotation → Source → Run → Model → Dataset。

Source 类型：`teacher` / `student` / `human` / `imported` / `derived`。

示例：`{ "source": "teacher", "model_id": "locateanything_tw_v0", "run_id": "tw_iter_0003" }`。

## 3. Review 模型（§1.7–1.9）

- 流水线：Original Annotation + Decision Log → Resolved Annotation → Ground Truth。
- Decision 类型：accept_teacher / accept_student / modify / delete / add / merge / split / empty_image / skip。
- Reason 类型：class_confusion / false_positive / false_negative / fragmentation / duplicate / localization_error / human_override / other。
- Review Queue 优先级（有限人工预算集中于高信息增益分歧）：

```text
P0: class mismatch
P1: teacher_only, student_only
P2: low IoU, fragmentation
P3: agreement samples（抽检）
```

- GT 可信度层级：Human GT > Teacher/Student 预测 > Heuristic 伪标签（§3.1）。

## 4. Artifact Store（§1.27）

```text
locateflow/
├── data/{datasets,manifests,annotations,reviews,ground_truth}
├── models/{teachers,students,exports}
├── runs/<run_id>/
├── reports/
└── index/locateflow.sqlite
```

SQLite 只负责索引与查询加速；删除后必须能由 Filesystem 重建（reindex）。

## 5. 不可变与校验（§3.2–3.3）

一旦完成不得原地修改：Dataset Version / Independent Test Set / Ground Truth Version / Model Version / Run / Evaluation Result / Export Artifact。

关键 Artifact 记录 SHA256：dataset manifest / model checkpoint / recipe / review decision / evaluation result / export artifact。

## 6. 审计（§3.4）

- Model → Run → Training Recipe → Dataset Version → GT → Review Decisions → Original Images（任意模型可反查）。
- GT → Human Decision → Teacher/Student Candidate → Original Annotation（任意 GT 可反查）。

## 7. 回滚（§5）

- Run 失败 → retry；Artifact 污染 → rollback 到最近稳定 Artifact。
- Model ACTIVE → 退回 previous VALIDATED；禁止删除历史模型。
- Dataset 错误数据 v3 → 不得 overwrite，必须 v4。

## 8. 命名规范（§1.39）

- 新实体统一 `<domain>_<purpose>_<version>`：`elevator_tw_v1`、`elevator_tw_independent_test_v1`、`locateanything_tw_v1`、`yolo26s_tw_v3`、`tw_iter_0004`。
- 禁止：`final / final2 / latest / new / new2 / test / test_new`。

## 9. 研究侧事实（与规范对齐的现状盘点）

| 研究期资产 | 事实 | 工程化处理 |
|---|---|---|
| `elevator_sample_tw` 120 图 | 报告 12：4 组 ×30 采样；教师 124 框（scooter 64 / bicycle 60） | 注册为 Dataset v1，通过 Manifest 引用 |
| `elevator_sample_tw_gt` 81 框 | 报告 13：人工复核 accept 77 / delete 43 / wrong_class 4 → 81 框 GT | 注册为 GT Version v1 |
| `yolo_detect_tw2k` train 2106 / val 12 | 报告 14：1998 伪标签 + 108 人工 GT；val 12 图人工 GT | 注册为 training Dataset v3 |
| `elevator_test_pool` 200 图 | 报告 15：教师 343 框；55.2% 一致率；复核工件就绪 | 注册为 independent_test_v1；完成 GT 后 IMMUTABLE |
| 审查发现 LBD 2408 份 txt 与图片失配 | reports/11 审计 | 作为历史脏数据只读归档，不进入新实体命名 |

## 10. 风险与权衡

1. Manifest 全量记录 annotation 会增加存储与写入成本，但这是"数据事实源"的必要代价；建议 annotations 按 image 粒度分片，避免单文件过大。
2. 历史目录不重命名（保持可追溯）会带来命名混乱风险，必须靠 Manifest 统一寻址，杜绝靠路径猜版本。
3. 空图负样本（报告 13：49/120 图全删框）属于合法 GT（empty_image），Manifest 必须显式支持"图无框"，否则会丢失背景负样本信息。

## 11. 下一步

- P0 时落地 Manifest Schema 与 Artifact Store 目录骨架；
- P2 时把研究期 decisions.json（报告 13/15 的复核裁决）迁移为 Decision Log 格式。

## 12. 关联

- PROJECT.md：§1.4–1.9、§1.27、§1.39、§3、§5
- 研究报告：locate_anything reports/11（LBD 失配审计）、12、13、14、15