"""CROSSCHECK stage: wrap scripts/loop/cross_check.py (teacher vs YOLO critic).

Dispatch through Runtime (WSL yolo env first, Windows conda fallback).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from app.pipeline.stages.base import Stage


class CrossCheckStage(Stage):
    name = "CROSSCHECK"
    needs_gpu = True

    def execute(self, inputs: dict) -> dict:
        repo = Path(self.run_dir).parents[1]
        script = repo / "scripts" / "loop" / "cross_check.py"
        sample_dir = inputs["sample_dir"]
        out = self.run_dir / "artifacts" / "crosscheck"
        out.mkdir(parents=True, exist_ok=True)
        args = [
            self.runtime.path(str(script)),
            "--data", self.runtime.path(str(sample_dir)),
            "--model", inputs.get("model", "/home/xu/data/yolo_runs/tw_run_v3/weights/best.pt"),
            "--out", self.runtime.path(str(out)),
            "--imgsz", str(inputs.get("imgsz", 640)),
            "--conf", str(inputs.get("conf", 0.25)),
            "--iou-thr", str(inputs.get("iou_thr", 0.5)),
        ]
        cmd = self.runtime.python_cmd("student", *args)
        timeout = float(inputs.get("timeout", 3600))
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"crosscheck failed (rc={proc.returncode}):\n"
                f"{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"
            )
        return {
            "crosscheck_out": str(out),
            "cmd": " ".join(cmd),
        }