"""TEACHER_TRAIN stage: LoRA fine-tune of LocateAnything (PROJECT.md §1.24).

Wraps scripts/train/train_lora.sh (bash launcher, WSL-only: deepspeed +
torch.distributed). MODEL_PATH override points to the validated base model.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from app.pipeline.stages.base import Stage

BASE_MODEL = "/home/xu/data/models/LocateAnything-3B"


class TeacherTrainStage(Stage):
    name = "TEACHER_TRAIN"
    needs_gpu = True

    def execute(self, inputs: dict) -> dict:
        repo = Path(self.run_dir).parents[1]
        script = repo / "scripts" / "train" / "train_lora.sh"
        recipe = Path(inputs["recipe_path"])
        out = self.run_dir / "artifacts" / "teacher_lora" / inputs.get("name", "teacher_tw_v1")
        out.mkdir(parents=True, exist_ok=True)
        env = {
            "MODEL_PATH": inputs.get("model_path", BASE_MODEL),
            "CONDA_ENV": inputs.get("conda_env", "locate_anything_sft"),
        }
        args = [
            "bash", self.runtime.path(str(script)),
            "--meta", self.runtime.path(str(recipe)),
            "--output", self.runtime.path(str(out)),
            "--steps", str(inputs.get("steps", 150)),
            "--seq", str(inputs.get("seq", 1536)),
            "--lr", str(inputs.get("lr", 2e-5)),
            "--rank", str(inputs.get("rank", 64)),
            "--save-steps", str(inputs.get("save_steps", 50)),
        ]
        cmd = self.runtime.bash_cmd(env, *args)
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=float(inputs.get("timeout", 14400)),
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"teacher train failed (rc={proc.returncode}):\n"
                f"{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}"
            )
        return {"teacher_lora_dir": str(out), "cmd": " ".join(cmd)}