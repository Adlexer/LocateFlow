"""Automatic report generation (PROJECT.md §1.35-1.38, P5).

Data comes from Run / Metric / Dataset / Model / Decision (never hand-copied).
Generated under reports/platform/ to avoid clobbering the skill-maintained
root progress/result reports and the manual phase-report INDEX (deviation note
in reports/08).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.core.convergence import ConvergenceService
from app.core.model_service import ModelService
from app.storage.artifact_store import ArtifactStore


class ReportService:
    def __init__(self, store: ArtifactStore, model_service: ModelService | None = None) -> None:
        self.store = store
        self.models = model_service or ModelService(store)
        self.convergence = ConvergenceService(store)

    def _runs(self) -> list[dict]:
        runs_root = self.store.root / "runs"
        out = []
        if runs_root.is_dir():
            for d in sorted(runs_root.iterdir()):
                meta = d / "run.json"
                state = d / "state.json"
                if meta.exists() and state.exists():
                    m = json.loads(meta.read_text(encoding="utf-8"))
                    s = json.loads(state.read_text(encoding="utf-8"))
                    out.append({**m, "state": s.get("state"), "stage_results": s.get("stage_results", {})})
        return out

    def generate(self) -> dict[str, str]:
        out_dir = self.store.root / "reports" / "platform"
        out_dir.mkdir(parents=True, exist_ok=True)
        runs = self._runs()
        models = self.models.list()
        conv = self.convergence.evaluate_runs()
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

        # ---- progress report ----
        latest = runs[-1] if runs else None
        lines = [
            "# Progress Report (auto)",
            "",
            f"- 生成时间：{now}",
            f"- 当前 Run：{latest['id']}（{latest['state']}）" if latest else "- 当前 Run：无",
            "",
            "## Runs",
            "",
            "| Run | State | Stages | Created |",
            "|-----|-------|--------|---------|",
        ]
        for r in runs:
            lines.append(f"| {r['id']} | {r['state']} | {', '.join(r['stages'])} | {r['created_at'][:19]} |")
        lines += ["", "## 收敛状态", "", f"- **{conv['status']}**（连续通过 {conv['consecutive_passes']}/{conv['required_consecutive']} 轮）", ""]
        progress = "\n".join(lines)

        # ---- result report ----
        rlines = [
            "# Result Report (auto)",
            "",
            f"- 生成时间：{now}",
            "",
            "## Models",
            "",
            "| ID | Kind | State | mAP50 | mAP50-95 | F1 |",
            "|----|------|-------|-------|----------|----|",
        ]
        for m in models:
            mm = m.get("metrics", {})
            rlines.append(
                f"| {m['id']} | {m['kind']} | {m['state']} | {mm.get('mAP50', '-')} | "
                f"{mm.get('mAP50_95', '-')} | {mm.get('f1', '-')} |"
            )
        rlines += ["", "## 收敛", "", f"- {conv['status']}（阈值：修正率<5%，一致率>95%，窗口≥500 框，连续 2 轮）", ""]
        result = "\n".join(rlines)

        # ---- runs index (PROJECT.md §1.38) ----
        ilines = [
            "# Runs Index (auto)",
            "",
            "| Report ID | Run ID | Date | Dataset | Model | Purpose | Conclusion | Status |",
            "|-----------|--------|------|---------|-------|---------|------------|--------|",
        ]
        for r in runs:
            date = r["created_at"][:10]
            ilines.append(
                f"| {r['id']} | {r['id']} | {date} | {r.get('dataset_version', '-')} | "
                f"{r.get('teacher_version') or r.get('student_version') or '-'} | "
                f"{', '.join(r['stages'])} | {r['state']} | {r['state']} |"
            )
        index = "\n".join(ilines)

        paths = {
            "progress_report": out_dir / "progress_report.md",
            "result_report": out_dir / "result_report.md",
            "INDEX": out_dir / "INDEX.md",
        }
        for key, path in paths.items():
            path.write_text(
                {"progress_report": progress, "result_report": result, "INDEX": index}[key],
                encoding="utf-8",
            )
        return {k: str(v) for k, v in paths.items()}