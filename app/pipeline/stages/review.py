"""REVIEW stage: build a review manifest from crosscheck worksheet (PROJECT.md §1.7-1.8).

The manifest is apply_review.py-compatible (research format) plus UI extras
(src servable path, per-image priority). Queue priority follows §1.8:
  P0 class mismatch > P1 teacher_only/student_only > P2 low IoU > P3 agreement.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.pipeline.stages.base import Stage

CLASSES = ["electric scooter", "bicycle"]
LOW_IOU = 0.35


def queue_priority(verdicts: list[dict]) -> int:
    """0=class mismatch, 1=only-side, 2=low IoU, 3=agreement."""
    if any(v.get("verdict") == "class_mismatch" for v in verdicts):
        return 0
    if any(v.get("verdict") in ("teacher_only", "yolo_only") for v in verdicts):
        return 1
    if any((v.get("iou") or 1.0) < LOW_IOU for v in verdicts):
        return 2
    return 3


def build_review_manifest(
    run_id: str,
    sample_dir: Path,
    worksheet_path: Path,
) -> dict:
    images = []
    box_id = 0
    for line in worksheet_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        rel = rec["image"]
        verdicts = rec.get("verdicts", [])
        boxes = []
        for v in verdicts:
            t = v.get("teacher")
            if not t:
                continue
            box_id += 1
            boxes.append(
                {
                    "id": box_id,
                    "class": t["class"],
                    "xyxy": t["xyxy"],
                    "yolo_verdict": v.get("verdict"),
                }
            )
        yolo_boxes = [
            v["yolo"] for v in verdicts if v.get("yolo")
        ]
        images.append(
            {
                "image": rel,
                "src": f"runs/{run_id}/artifacts/sample/{rel}",
                "boxes": boxes,
                "yolo_boxes": yolo_boxes,
                "priority": queue_priority(verdicts),
            }
        )
    return {
        "title": f"Run {run_id} review",
        "classes": CLASSES,
        "images": images,
        "notes": {"total_boxes": box_id},
    }


class ReviewStage(Stage):
    name = "REVIEW"

    def execute(self, inputs: dict) -> dict:
        sample_dir = Path(inputs["sample_dir"])
        run_id = self.run_dir.name
        worksheet = self.run_dir / "artifacts" / "crosscheck" / "worksheet.jsonl"
        if not worksheet.exists():
            raise FileNotFoundError(f"missing crosscheck worksheet: {worksheet}")
        manifest = build_review_manifest(run_id, sample_dir, worksheet)
        out = self.run_dir / "artifacts" / "review" / "manifest.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return {"review_manifest": str(out), "total_boxes": manifest["notes"]["total_boxes"]}