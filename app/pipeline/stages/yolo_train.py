"""YOLO_TRAIN stage: recipe-driven YOLO fine-tune (PROJECT.md §7 P3, §1.19).

Dispatches scripts/yolo/train_yolo_generic.py via Runtime (WSL yolo env first,
Windows conda fallback). GPU lock held by the caller.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from app.pipeline.stages.base import Stage


def resolve_data_yaml(inputs: dict) -> str:
    """data_yaml from config, else from the run-local BUILD_GT output (data.yaml)."""
    data_yaml = inputs.get("data_yaml")
    if not data_yaml:
        gt = inputs.get("gt_dir")
        if gt:
            cand = Path(gt) / "data.yaml"
            if cand.exists():
                data_yaml = str(cand)
    if not data_yaml:
        raise FileNotFoundError(
            "YOLO_TRAIN 需要 config.data_yaml（或先跑 BUILD_GT 生成 run 内 GT 的 data.yaml）"
        )
    return data_yaml


class YOLOTrainStage(Stage):
    name = "YOLO_TRAIN"
    needs_gpu = True

    def execute(self, inputs: dict) -> dict:
        repo = Path(self.run_dir).parents[1]
        script = repo / "scripts" / "yolo" / "train_yolo_generic.py"
        weights_default = str(repo / "yolo26s.pt")
        project = self.run_dir / "artifacts" / "yolo_train"
        project.mkdir(parents=True, exist_ok=True)
        name = inputs.get("name", self.run_dir.name)
        args = [
            self.runtime.path(str(script)),
            "--data", self.runtime.path(resolve_data_yaml(inputs)),
            "--project", self.runtime.path(str(project)),
            "--name", name,
            "--weights", self.runtime.path(inputs.get("weights", weights_default)),
            "--epochs", str(inputs.get("epochs", 200)),
            "--imgsz", str(inputs.get("imgsz", 640)),
            "--batch", str(inputs.get("batch", 16)),
            "--lr0", str(inputs.get("lr0", 0.01)),
            "--freeze", str(inputs.get("freeze", 0)),
            "--patience", str(inputs.get("patience", 100)),
            "--seed", str(inputs.get("seed", 42)),
            "--device", str(inputs.get("device", "0")),
        ]
        cmd = self.runtime.python_cmd("student", *args)
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=float(inputs.get("timeout", 7200)),
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"yolo train failed (rc={proc.returncode}):\n"
                f"{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}"
            )
        best = project / name / "weights" / "best.pt"
        return {
            "train_dir": str(project / name),
            "best_pt": str(best),
            "cmd": " ".join(cmd),
        }