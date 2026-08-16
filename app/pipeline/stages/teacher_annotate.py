"""TEACHER_ANNOTATE stage: wrap scripts/annotation/annotate_yolo.py (adapter).

Dispatch goes through Runtime (WSL locate_anything_sft first, Windows conda
fallback). GPU lock is held by the caller (RunService) around this stage.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from app.pipeline.stages.base import Stage


class TeacherAnnotateStage(Stage):
    name = "TEACHER_ANNOTATE"
    needs_gpu = True

    def execute(self, inputs: dict) -> dict:
        repo = Path(self.run_dir).parents[1]
        script = repo / "scripts" / "annotation" / "annotate_yolo.py"
        sample_dir = inputs["sample_dir"]
        out = self.run_dir / "artifacts" / "teacher"
        out.mkdir(parents=True, exist_ok=True)
        args = [
            self.runtime.path(str(script)),
            "--data", self.runtime.path(str(sample_dir)),
            "--classes", inputs.get("classes", "electric scooter,bicycle"),
            "--model", inputs.get("model", "/home/xu/data/models/LocateAnything-3B"),
            "--out", self.runtime.path(str(out)),
            "--mode", inputs.get("mode", "hybrid"),
            "--max-new-tokens", str(inputs.get("max_new_tokens", 8192)),
            "--no-preview",
            "--device", inputs.get("device", "cuda"),
        ]
        cmd = self.runtime.python_cmd("teacher", *args)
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
                f"teacher annotate failed (rc={proc.returncode}):\n"
                f"{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"
            )
        return {
            "teacher_out": str(out),
            "annotated_dir": str(sample_dir),
            "cmd": " ".join(cmd),
        }