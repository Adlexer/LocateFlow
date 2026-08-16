"""SAMPLE stage: copy a seeded subset of images into the run artifact dir."""
from __future__ import annotations

import random
import shutil
from pathlib import Path

from app.pipeline.stages.base import Stage

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


class SampleStage(Stage):
    name = "SAMPLE"

    def execute(self, inputs: dict) -> dict:
        src = Path(inputs["source_dir"])
        count = int(inputs.get("count", 10))
        seed = int(inputs.get("seed", 7))
        out = self.run_dir / "artifacts" / "sample"
        out.mkdir(parents=True, exist_ok=True)
        images = sorted(
            p for p in src.rglob("*") if p.suffix.lower() in IMAGE_EXTS
        )
        if not images:
            raise FileNotFoundError(f"no images under {src}")
        rng = random.Random(seed)
        chosen = rng.sample(images, min(count, len(images)))
        copied = []
        for img in chosen:
            dst = out / img.name
            shutil.copy2(img, dst)
            copied.append(img.name)
        (out / "classes.txt").write_text(
            "electric scooter\nbicycle\n", encoding="utf-8"
        )
        return {"sample_dir": str(out), "images": copied, "count": len(copied)}