# 10 Phase P7 —— Production Baseline（LocateFlow v1.0）

- 日期：2026-08-16
- 承接：报告 09（P6 Agent Integration）
- 定位：PROJECT.md §7 P7；平台 v1.0 全能力验收
- 状态：pending（未开始）

---

## 0. 结论（TL;DR）

1. P7 目标：LocateFlow Annotation Platform v1.0，具备 PROJECT.md 所列全能力清单。
2. 验收 = 六项架构验收准则（§10 A–F）全部满足：用户体验 / 可复现 / 可靠 / 治理 / Agent 独立 / 历史兼容。
3. 历史兼容是硬约束：`reports/01-15`（研究侧）与 `scripts/*` 保持可追溯，平台重构不得破坏历史实验复现。

---

## 1. 目标

把 P0–P6 的产物收敛为可交付的 v1.0，并做最终全量验收。

## 2. 产物（PROJECT.md §7 P7 能力清单）

```text
✓ Web UI            ✓ Dataset management    ✓ Run management
✓ Human review      ✓ GT governance         ✓ YOLO training
✓ Teacher LoRA feedback ✓ Model registry    ✓ Evaluation
✓ Convergence       ✓ Reports              ✓ CLI
✓ Agent API         ✓ Resume               ✓ Idempotency
✓ Rollback          ✓ Audit trail
```

## 3. 验收标准（PROJECT.md §10 A–F）

- A. 用户体验：普通用户"打开网页 → 创建 Run → 审核 → 训练 → 查看结果"即可完成一轮闭环，无需 Agent。
- B. 可复现：任意 Model → Run → Dataset → GT → Recipe 全部可追溯。
- C. 可靠：浏览器关闭 Run 不丢失；进程失败可 Resume/Retry；Stage 重复执行不污染 Artifact。
- D. 治理：人工修改全部可审计；模型与 Dataset 不可覆盖历史版本。
- E. Agent 独立：Agent 完全退出平台仍可独立工作；再启动可读取 Platform State。
- F. 历史兼容：研究侧 `reports/01-15` 与 `scripts/*` 保持可追溯。

## 4. 设计要点

- 端到端测试（§6.3）：固定 tiny fixture（10 images）执行 iterate，要求所有 Stage 完成、Run COMPLETED、Artifacts 完整、Metrics/Report 可生成。
- 回归测试（§6.4）：YOLO26s v3 mAP50 ≈ 0.995 / mAP50-95 ≈ 0.954 作为历史基准，任何重构不得破坏。
- 集成测试（§6.2）：Dataset → Teacher → Crosscheck → Review → GT 至少覆盖。

## 5. 研究侧事实（v1.0 验收数据锚点）

- 教师：LocateAnything ~3.83B + LoRA run_v{n}（两轮车 F1 0.751 基线，reports/13）
- 学生：YOLO26s v3（mAP50 0.995 / mAP50-95 0.954，reports/14）
- 独立测试：200 图 / 343 教师框 / 一致率 55.2%（reports/15）——作为 v1.0 上线前的 Golden Workflow 验收数据
- 收敛目标：修正率 <5% 且一致率 >95%（≥500 框窗口，连续 2 轮，reports/10）

## 6. 风险与权衡

1. v1.0 的范围控制：13 项能力全绿是理想态，P7 需按 A–F 验收准则排优先级（用户闭环体验 > 边缘能力）。
2. 历史兼容 vs 重构：scripts 迁移四阶段（wrap→refactor→move→remove）必须在 v1.0 完成前收敛，避免"双轨运行"长期并存。
3. 数据规模：200 图 GT 是 v1.0 验收的最小可信口径；若复核未完成，验收结论需明确标注"基于 12 图 val"的局限。

## 7. 下一步（发布前）

- [ ] 全能力清单逐项验收
- [ ] 10-images tiny fixture 端到端 + v3 回归
- [ ] 200 图独立 GT 完成后的最终评估与收敛状态发布
- [ ] 文档与安装（launcher / README / 环境说明）

## 8. 关联

- PROJECT.md：§6、§7 P7、§10
- 研究报告：locate_anything reports/10、13、14、15