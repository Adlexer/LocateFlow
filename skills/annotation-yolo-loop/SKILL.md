---
name: annotation-yolo-loop
description: LocateFlow Agent Integration Adapter（P6，PROJECT.md §1.34/§7 P6/§10-E）：Agent 通过 Control Plane API 操作平台（创建/启动 Run、审核裁决、训练、评估、模型提升），不直接修改 Artifact。当需要推进 LocateFlow 标注/训练闭环时使用。
---

# annotation-yolo-loop（LocateFlow Agent 接入适配器）

## 定位

Agent 是 LocateFlow 的一个**客户端**（PROJECT.md §11：Agent 是操作员之一）。本 skill 把平台能力
暴露为 API 命令，使 Agent 能：创建 Run → 启动 → 拉取审核队列 → 提交裁决 → 训练 → 评估 → 提升模型。

平台默认地址：`http://127.0.0.1:8767`；客户端：`scripts/lf_client.py`（零依赖，stdlib）。

## 硬性规则（违反即失败）

1. **只走 API**：所有操作通过 `lf_client.py`（或等价 HTTP 调用），禁止直接执行
   `python scripts/...` / `bash ...` / 直接读写 `runs/ models/ data/`。
2. **不拥有状态**：Run 状态、Model Registry、Source of Truth 全部以平台返回为准，不猜测、不本地缓存。
3. **不可变**：不覆盖 Dataset/Model/Run 历史；需要新版本就新建。
4. **审核裁决**：人工裁决走 Review API；Agent 不得伪造 human 裁决（`user` 应标记为 agent，若 UI 支持）。

## 命令

| 命令 | 对应 API | 说明 |
|---|---|---|
| `lf run-create <project_id> --stages SAMPLE TEACHER_ANNOTATE CROSSCHECK --config '{...}'` | POST /api/runs | 创建 Run |
| `lf run-start <run_id>` | POST /api/runs/{id}/start | 启动/续跑（REVIEW 后停在 WAITING_REVIEW） |
| `lf run-status <run_id>` | GET /api/runs/{id} | 状态 + 阶段结果 |
| `lf review-get <run_id>` | GET /api/reviews/{run_id} | 审核队列（优先级排序 + 进度） |
| `lf review-decision <run_id> <image> <accept\|delete\|wrong_class> --box-id N` | POST /api/reviews/{run_id}/decision | 提交裁决 |
| `lf train-student <project_id> --data-yaml ... --epochs ...` | POST /api/runs (YOLO_TRAIN) | 学生训练 |
| `lf train-teacher <project_id> --recipe ... --steps ...` | POST /api/runs (TEACHER_TRAIN) | 教师 LoRA（WSL） |
| `lf eval <project_id> --model ... --data-yaml ...` | POST /api/runs (EVALUATE) | 模型评估 |
| `lf model-promote <id> --kind student` | POST /api/models/{id}/promote | 提升（教师需先过 Regression Gate） |
| `lf model-reject <id> --kind teacher` | POST /api/models/{id}/reject | 拒绝候选 |
| `lf convergence` | GET /api/convergence | 收敛状态 |
| `lf report-generate` | POST /api/reports/generate | 自动报告（reports/platform/） |

## 典型闭环（示例）

```bash
# 1) 创建并启动一轮标注→交叉校验→审核
lf run-create elevator_two_wheel --stages SAMPLE TEACHER_ANNOTATE CROSSCHECK REVIEW \
   --config '{"source_dir":"C:/Data/datasets/elevator_test_pool","count":10,"seed":7}'
lf run-start iter_0003          # REVIEW 后停在 WAITING_REVIEW

# 2) 拉取审核队列，提交裁决（模拟策略：agree→accept / mismatch→wrong_class / only→delete）
lf review-get iter_0003
lf review-decision iter_0003 "<image>" accept --box-id 1

# 3) 审核完成后继续 BUILD_GT，然后训练/评估
lf run-start iter_0003          # -> BUILD_GT -> COMPLETED
lf train-student elevator_two_wheel --data-yaml C:/Data/datasets/yolo_detect_tw2k/data.yaml --epochs 200
lf eval elevator_two_wheel --model <best.pt> --data-yaml C:/Data/datasets/yolo_detect_tw2k/data.yaml
lf model-promote yolo26s_tw_v4 --kind student

# 4) 收敛状态
lf convergence
```

## 校验（Agent 不自证）

- 关键结论（指标/收敛/模型状态）一律以平台 API 返回为准，并在最终答复中给出 run_id / model_id 便于回溯。
- 修改型操作（裁决、提升、拒绝）会写入不可变历史，可审计。