"""BUILD_GT stage: apply human decisions -> ground truth (PROJECT.md §1.9).

Wraps scripts/elevator/apply_review.py (adapter). Pure-python, runs on the
platform env (Windows conda or WSL locateflow) via Runtime.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from app.pipeline.stages.base import Stage


class BuildGTStage(Stage):
    name = "BUILD_GT"

    def execute(self, inputs: dict) -> dict:
        repo = Path(self.run_dir).parents[1]
        script = repo / "scripts" / "elevator" / "apply_review.py"
        sample_dir = Path(inputs["sample_dir"])
        manifest = Path(inputs.get("review_manifest", self.run_dir / "artifacts" / "review" / "manifest.json"))
        decisions = self.run_dir / "decisions" / "decisions.json"
        if not manifest.exists():
            raise FileNotFoundError(f"missing review manifest: {manifest}")
        if not decisions.exists():
            raise FileNotFoundError(f"missing decisions: {decisions} (review first)")
        out = self.run_dir / "artifacts" / "gt"
        out.mkdir(parents=True, exist_ok=True)
        args = [
            self.runtime.path(str(script)),
            "--manifest", self.runtime.path(str(manifest)),
            "--decisions", self.runtime.path(str(decisions)),
            "--data", self.runtime.path(str(sample_dir)),
            "--out", self.runtime.path(str(out)),
        ]
        cmd = self.runtime.python_cmd("platform", *args)
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=float(inputs.get("timeout", 600)),
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"build_gt failed (rc={proc.returncode}):\n"
                f"{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"
            )
        classes = ["electric scooter", "bicycle"]
        classes_txt = out / "classes.txt"
        if classes_txt.exists():
            classes = [ln.strip() for ln in classes_txt.read_text(encoding="utf-8").splitlines() if ln.strip()]
        data_yaml = {
            "path": str(out).replace("\\", "/"),
            "train": str(out).replace("\\", "/"),
            "val": str(out).replace("\\", "/"),
            "nc": len(classes),
            "names": classes,
        }
        (out / "data.yaml").write_text(
            "path: " + data_yaml["path"] + "\ntrain: " + data_yaml["train"] + "\nval: " + data_yaml["val"]
            + "\nnc: " + str(data_yaml["nc"]) + "\nnames: " + str(classes) + "\n",
            encoding="utf-8",
        )
        return {"gt_dir": str(out), "gt_data_yaml": str(out / "data.yaml")}