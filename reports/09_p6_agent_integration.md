# 09 Phase P6 —— Agent Integration（Agent 接入适配层）

- 日期：2026-08-16
- 承接：报告 08（P5 Convergence Engine）
- 定位：PROJECT.md §7 P6；Agent 从"直接执行脚本"降级为"平台客户端"
- 状态：done（2026-08-17 交付：skills/annotation-yolo-loop/SKILL.md + scripts/lf_client.py；Agent 仅经 API 操作，不直接改 Artifact）

---

## 0. 结论（TL;DR）

1. P6 目标：`skills/annotation-yolo-loop/SKILL.md` 作为 Agent Integration Adapter，验收 = **Agent 不直接修改 Artifact**。
2. Agent 通过 Control Plane API 操作平台：create_run / start_run / get_run_status / get_review_queue / submit_review / start_training / get_metrics / promote_model；永远不拥有 source of truth / run state / model registry（§1.34）。
3. 研究期 skill 草案（locate_anything/skills/annotation-yolo-loop/SKILL.md，reports/10 §5）作为基础，P6 重写为 API 客户端语义。

---

## 1. 目标

让 Codex/Agent 成为平台的一个操作员客户端，而不是唯一执行者；Agent 退出后平台仍可独立工作（§10-E）。

## 2. 产物（PROJECT.md §7 P6）

- `skills/annotation-yolo-loop/SKILL.md`（平台版，命令 = API 调用）
- Agent 端小工具/文档：如何 create/start/status/queue/decision/training/metrics/promote
- 验收用例：Agent 启动 → 读取 Platform State → 创建并推进一个 Run → 全程未直接写 Artifact

## 3. 验收标准

- Agent 不直接执行 `python scripts/...` / `bash ...`；
- Agent 再启动时可读取平台状态并继续（§10-E）；
- Agent 的行为全部可审计（走 API 即留痕）。

## 4. 设计要点

- Agent 命令映射（§1.34）：`create_run → POST /api/runs`、`start_run → POST /api/runs/{id}/start`、`get_run_status → GET /api/runs/{id}`、`get_review_queue → GET /api/reviews/{run_id}`、`submit_review → POST /api/reviews/{run_id}/decision`、`start_training → POST /api/training/student|teacher`、`get_metrics → GET /api/evaluations/{run_id}`、`promote_model → POST /api/models/{id}/promote`。
- 研究期 skill 的命令（init/annotate/review/apply/train/export/iterate/status，reports/10 §5）需在 P6 重新映射：`annotate` → Run 中的 TeacherAnnotateStage，`apply` → GT Builder，`iterate` → 触发一轮 Pipeline Run。
- Agent 永远不拥有：source of truth / run state / model registry。

## 5. 研究侧事实

- reports/10 §5：研究期 skill 草案已定义命令集与双 report/INDEX 维护规则，并建议复制到 `~/.codex/skills` 安装。
- 现状：研究期闭环由 Agent 直接编排脚本（annotate_yolo.py / cross_check.py / apply_review.py 等），每轮都是手动/半自动；P6 后同一能力通过 API 暴露，脚本仅作为平台底层 runtime。

## 6. 风险与权衡

1. Agent 自由度与审计性冲突：API 化天然留痕，但要防止 Agent 绕过 API 直接碰 filesystem；平台层面用权限边界（Artifact 目录只允许平台进程写）兜底。
2. skill 版本与 API 版本耦合：P6 需明确 skill 支持的最低 API 版本，避免研究期"脚本路径漂移"重演。
3. 研究期 skill 中的人工复核仍需要人参与：P6 的 review 命令只负责"把队列交给用户/拉取裁决"，不能替代 P2 的 UI。

## 7. 下一步（进入 P7 前）

- [ ] Control Plane API 全部稳定后，编写平台版 SKILL.md
- [ ] 端到端用例：Agent 建 Run → 推进 → 读取状态 → 不直接写 Artifact
- [ ] 与 P2/P5 联动：review queue / convergence 状态可供 Agent 读取

## 8. 关联

- PROJECT.md：§1.34、§7 P6、§10-E
- 研究报告：locate_anything reports/10（skill 草案）
---

## 9. 平台 P6 交付（2026-08-17）

- ✅ `scripts/lf_client.py`：Control Plane API 客户端（stdlib 零依赖；project/run/review/train/eval/model/convergence/report 命令）
- ✅ `skills/annotation-yolo-loop/SKILL.md`：Agent Integration Adapter——硬性规则（只走 API、不拥有状态、不可变、不伪造 human 裁决）+ 命令表 + 典型闭环示例
- ✅ 验证：run-list/run-status/convergence/model-list/report-generate 等命令对平台实测通过
- ✅ 验收对齐（§10-E）：Agent 完全退出平台仍可独立工作；Agent 再启动可读平台状态
- 修复：客户端 stdout 强制 UTF-8（避免历史 stage error 中 U+FFFD 在 gbk 控制台打印失败）
- ⏳ 端到端 agent 用例（建 Run→推进→不写 Artifact）随 P7 全能力验收执行