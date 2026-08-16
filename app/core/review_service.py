"""Review service (PROJECT.md §1.7-1.9): serve review queue + record decisions.

Decisions are stored at runs/<id>/decisions/decisions.json in the
apply_review.py-compatible format:
  {"decisions": {"<box_id>": "accept|delete|wrong_class"}, "missing": [{...}]}
Review never mutates original annotations; GT is built separately (BUILD_GT).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.core.run_service import RunNotFoundError
from app.pipeline.stages.review import build_review_manifest
from app.storage.artifact_store import ArtifactStore

DECISION_VALUES = {"accept", "delete", "wrong_class", "add", "skip", "empty_image"}


class ReviewError(ValueError):
    pass


class ReviewService:
    def __init__(self, store: ArtifactStore) -> None:
        self.store = store

    # ---- paths ----
    def _manifest_path(self, run_id: str) -> Path:
        return self.store.run_dir(run_id) / "artifacts" / "review" / "manifest.json"

    def _decisions_path(self, run_id: str) -> Path:
        return self.store.run_dir(run_id) / "decisions" / "decisions.json"

    # ---- manifest (build lazily from existing run artifacts if needed) ----
    def _ensure_manifest(self, run_id: str) -> dict:
        p = self._manifest_path(run_id)
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        run_dir = self.store.run_dir(run_id)
        sample = run_dir / "artifacts" / "sample"
        worksheet = run_dir / "artifacts" / "crosscheck" / "worksheet.jsonl"
        if not (sample.is_dir() and worksheet.exists()):
            raise ReviewError(
                f"run {run_id} has no reviewable artifacts (need SAMPLE+CROSSCHECK)"
            )
        manifest = build_review_manifest(run_id, sample, worksheet)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return manifest

    # ---- decisions ----
    def _load_decisions(self, run_id: str) -> dict:
        p = self._decisions_path(run_id)
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        return {"decisions": {}, "missing": []}

    def _save_decisions(self, run_id: str, data: dict) -> None:
        p = self._decisions_path(run_id)
        p.parent.mkdir(parents=True, exist_ok=True)
        data["updated_at"] = datetime.now(timezone.utc).isoformat()
        p.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # ---- API ----
    def get_review(self, run_id: str) -> dict:
        if not (self.store.run_dir(run_id) / "run.json").exists():
            raise RunNotFoundError(run_id)
        manifest = self._ensure_manifest(run_id)
        decisions = self._load_decisions(run_id)
        total = manifest["notes"]["total_boxes"]
        reviewed = sum(
            1 for b in decisions["decisions"] if decisions["decisions"][b] != "skip"
        )
        # queue ordered by priority, then unresolved
        queue = sorted(
            (
                im
                for im in manifest["images"]
                if any(
                    decisions["decisions"].get(str(b["id"]), "pending") == "pending"
                    for b in im["boxes"]
                )
            ),
            key=lambda im: (im["priority"], im["image"]),
        )
        return {
            "run_id": run_id,
            "title": manifest["title"],
            "classes": manifest["classes"],
            "images": manifest["images"],
            "notes": manifest["notes"],
            "decisions": decisions["decisions"],
            "missing": decisions["missing"],
            "empty_images": decisions.get("empty_images", []),
            "progress": {"total_boxes": total, "reviewed_boxes": reviewed, "pending": total - reviewed},
            "queue": [im["image"] for im in queue],
        }

    def submit_decision(self, run_id: str, payload: dict) -> dict:
        if not (self.store.run_dir(run_id) / "run.json").exists():
            raise RunNotFoundError(run_id)
        manifest = self._ensure_manifest(run_id)
        decision = payload.get("decision")
        if decision not in DECISION_VALUES:
            raise ReviewError(f"invalid decision: {decision}")
        image = payload.get("image")
        im = next((i for i in manifest["images"] if i["image"] == image), None)
        if im is None:
            raise ReviewError(f"image not in review queue: {image}")

        data = self._load_decisions(run_id)
        if decision == "add":
            box = payload.get("box")
            if not box or not all(k in box for k in ("x1", "y1", "x2", "y2")):
                raise ReviewError("add decision requires box {x1,y1,x2,y2}")
            entry = {"image": image, **{k: box[k] for k in ("x1", "y1", "x2", "y2")}}
            if box.get("class"):
                entry["class"] = box["class"]
            data["missing"].append(entry)
        elif decision == "empty_image":
            # mark every teacher box on this image as deleted (GT effect: empty)
            for b in im["boxes"]:
                data["decisions"][str(b["id"])] = "delete"
            empties = data.setdefault("empty_images", [])
            if image not in empties:
                empties.append(image)
        else:
            box_id = payload.get("box_id")
            if box_id is None:
                raise ReviewError("box_id required for accept/delete/wrong_class/skip")
            boxes = im["boxes"]
            if not any(str(b["id"]) == str(box_id) for b in boxes):
                raise ReviewError(f"box_id {box_id} not in image {image}")
            data["decisions"][str(box_id)] = decision
        self._save_decisions(run_id, data)
        return self.get_review(run_id)


