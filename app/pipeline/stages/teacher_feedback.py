"""TEACHER_FEEDBACK stage: human GT -> LoRA dataset + recipe (PROJECT.md §1.24).

Wraps scripts/annotation/yolo_txt_to_manifest.py + build_train_jsonl.py
(pure python, platform env). Recipe paths are normalized to the active
backend (build_train_jsonl hardcodes /mnt/c; rewrite for Windows fallback).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.pipeline.stages.base import Stage


class TeacherFeedbackStage(Stage):
    name = "TEACHER_FEEDBACK"

    def execute(self, inputs: dict) -> dict:
        repo = Path(self.run_dir).parents[1]
        gt_dir = Path(inputs["gt_dir"])
        out = self.run_dir / "artifacts" / "lora_data"
        out.mkdir(parents=True, exist_ok=True)
        manifest = out / "manifest_hgt.jsonl"

        s1 = repo / "scripts" / "annotation" / "yolo_txt_to_manifest.py"
        cmd1 = self.runtime.python_cmd(
            "platform",
            self.runtime.path(str(s1)),
            "--data", self.runtime.path(str(gt_dir)),
            "--out", self.runtime.path(str(manifest)),
            "--classes", inputs.get("classes", "electric scooter,bicycle"),
        )
        self._run(cmd1, "yolo_txt_to_manifest")

        s2 = repo / "scripts" / "annotation" / "build_train_jsonl.py"
        cmd2 = self.runtime.python_cmd(
            "platform",
            self.runtime.path(str(s2)),
            "--manifest", self.runtime.path(str(manifest)),
            "--data", self.runtime.path(str(gt_dir)),
            "--out", self.runtime.path(str(out)),
            "--holdout", str(inputs.get("holdout", 12)),
            "--seed", str(inputs.get("seed", 42)),
            "--repeat", str(inputs.get("repeat", 3.0)),
            "--min-area", str(inputs.get("min_area", 0.002)),
        )
        self._run(cmd2, "build_train_jsonl")

        # normalize recipe paths to the active backend (build_train_jsonl writes /mnt/c)
        recipe_path = out / "recipe.json"
        recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
        ann = recipe.get("locany_pseudo_detect", {})
        if self.runtime.backend == "windows":
            for key in ("annotation", "root"):
                if key in ann and str(ann[key]).startswith("/mnt/"):
                    ann[key] = self._to_windows(ann[key])
            recipe_path.write_text(
                json.dumps(recipe, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        return {
            "lora_data_dir": str(out),
            "train_jsonl": str(out / "train.jsonl"),
            "val_jsonl": str(out / "val.jsonl"),
            "recipe_path": str(recipe_path),
        }

    @staticmethod
    def _to_windows(p: str) -> str:
        parts = p.lstrip("/").split("/")  # mnt/c/...
        if len(parts) >= 3 and parts[0] == "mnt":
            return parts[1].upper() + ":/" + "/".join(parts[2:])
        return p

    def _run(self, cmd: list[str], label: str) -> None:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"{label} failed (rc={proc.returncode}):\n"
                f"{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"
            )