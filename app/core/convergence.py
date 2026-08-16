"""Convergence engine (PROJECT.md §1.21-1.22, P5).

Formal convergence (per PROJECT.md):
  human_correction_rate < 5%  AND
  teacher_student_agreement > 95%  AND
  evaluation_window >= 500 boxes  AND
  conditions hold for 2 CONSECUTIVE rounds
Auxiliary gate (does not change the historical definition unless upgraded):
  class_confusion_rate < 1%

Agreement = agree / teacher_boxes (research convention, reports/10-16).
correction_rate = (add + delete + modify) / reviewed object decisions (skip excluded).
"""
from __future__ import annotations

import json
from pathlib import Path

from app.storage.artifact_store import ArtifactStore

THRESHOLDS = {
    "correction_rate": 0.05,
    "agreement": 0.95,
    "window_boxes": 500,
    "class_confusion": 0.01,
}
REQUIRED_CONSECUTIVE = 2


def round_metrics(round_data: dict) -> dict:
    tb = max(1, int(round_data.get("teacher_boxes", 0)))
    agree = int(round_data.get("agree", 0))
    mismatch = int(round_data.get("mismatch", 0))
    corrections = int(round_data.get("corrections", 0))
    reviewed = int(round_data.get("reviewed_boxes", 0))
    return {
        "round_id": str(round_data.get("round_id", "?")),
        "teacher_boxes": tb,
        "agree": agree,
        "mismatch": mismatch,
        "agreement": round(agree / tb, 4),
        "class_confusion_rate": round(mismatch / tb, 4),
        "correction_rate": round(corrections / reviewed, 4) if reviewed else None,
        "reviewed_boxes": reviewed,
    }


def _round_passes(m: dict) -> dict:
    cr = m["correction_rate"]
    return {
        "correction_rate_ok": cr is not None and cr < THRESHOLDS["correction_rate"],
        "agreement_ok": m["agreement"] > THRESHOLDS["agreement"],
        "window_ok": m["teacher_boxes"] >= THRESHOLDS["window_boxes"],
        "class_confusion_ok": m["class_confusion_rate"] < THRESHOLDS["class_confusion"],
    }


def evaluate(rounds: list[dict]) -> dict:
    metrics = [round_metrics(r) for r in rounds]
    passes = []
    for m in metrics:
        p = _round_passes(m)
        p["all"] = p["correction_rate_ok"] and p["agreement_ok"] and p["window_ok"]
        passes.append(p)
    consecutive = 0
    for p in reversed(passes):
        if p["all"]:
            consecutive += 1
        else:
            break
    converged = consecutive >= REQUIRED_CONSECUTIVE
    return {
        "status": "CONVERGED" if converged else "NOT_CONVERGED",
        "consecutive_passes": consecutive,
        "required_consecutive": REQUIRED_CONSECUTIVE,
        "thresholds": THRESHOLDS,
        "rounds": [
            {"metrics": m, "pass": p} for m, p in zip(metrics, passes)
        ],
    }


def run_round_data(run_id: str, crosscheck: dict, decisions: dict) -> dict:
    """Build a round from a run's crosscheck counters + review decisions."""
    corrections = 0
    reviewed = 0
    for d in decisions.get("decisions", {}).values():
        if d in ("delete", "wrong_class"):
            corrections += 1
        if d != "skip":
            reviewed += 1
    corrections += len(decisions.get("missing", []))
    reviewed += len(decisions.get("missing", []))
    return {
        "round_id": run_id,
        "teacher_boxes": int(crosscheck.get("teacher_boxes", 0)),
        "agree": int(crosscheck.get("agree", 0)),
        "mismatch": int(crosscheck.get("class_mismatch", 0)),
        "teacher_only": int(crosscheck.get("teacher_only", 0)),
        "yolo_only": int(crosscheck.get("yolo_only", 0)),
        "corrections": corrections,
        "reviewed_boxes": reviewed,
    }


class ConvergenceService:
    """Builds rounds from runs (crosscheck.json + decisions.json) and evaluates."""

    def __init__(self, store: ArtifactStore) -> None:
        self.store = store

    def rounds_from_runs(self) -> list[dict]:
        rounds = []
        runs_root = self.store.root / "runs"
        if not runs_root.is_dir():
            return rounds
        for d in sorted(runs_root.iterdir()):
            cc = d / "artifacts" / "crosscheck" / "crosscheck.json"
            dec = d / "decisions" / "decisions.json"
            if not cc.exists():
                continue
            crosscheck = json.loads(cc.read_text(encoding="utf-8"))
            decisions = (
                json.loads(dec.read_text(encoding="utf-8"))
                if dec.exists()
                else {"decisions": {}, "missing": []}
            )
            rounds.append(run_round_data(d.name, crosscheck, decisions))
        return rounds

    def evaluate_runs(self) -> dict:
        return evaluate(self.rounds_from_runs())