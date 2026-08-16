"""EVALUATE stage: YOLO val -> metrics (PROJECT.md §7 P3, §1.20-1.21)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.pipeline.stages.base import Stage


class EvaluateStage(Stage):
    name = "EVALUATE"
    needs_gpu = True

    def execute(self, inputs: dict) -> dict:
        repo = Path(self.run_dir).parents[1]
        script = repo / "scripts" / "yolo" / "val_yolo.py"
        out = self.run_dir / "artifacts" / "metrics" / "eval.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        args = [
            self.runtime.path(str(script)),
            "--model", self.runtime.path(inputs["model"]),
            "--data", self.runtime.path(str(inputs["data_yaml"])),
            "--imgsz", str(inputs.get("imgsz", 640)),
            "--device", str(inputs.get("device", "0")),
            "--out", self.runtime.path(str(out)),
        ]
        cmd = self.runtime.python_cmd("student", *args)
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=float(inputs.get("timeout", 3600)),
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"evaluate failed (rc={proc.returncode}):\n"
                f"{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}"
            )
        metrics = json.loads(out.read_text(encoding="utf-8"))
        return {"metrics": metrics, "metrics_path": str(out)}