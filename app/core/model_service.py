"""Model registry service (PROJECT.md §1.16-1.18).

Models are immutable versions under models/{students,teachers}/<id>.json.
Lifecycle: TRAINING -> CANDIDATE -> VALIDATED -> RELEASED/ACTIVE; REJECTED;
ACTIVE -> previous VALIDATED (rollback). History is never deleted.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.core.enums import ModelState
from app.storage.artifact_store import ArtifactStore

_PROMOTE_CHAIN: dict[ModelState, ModelState] = {
    ModelState.TRAINING: ModelState.CANDIDATE,
    ModelState.CANDIDATE: ModelState.VALIDATED,
    ModelState.VALIDATED: ModelState.RELEASED,
    ModelState.RELEASED: ModelState.ACTIVE,
}


class ModelError(ValueError):
    pass


class ModelService:
    def __init__(self, store: ArtifactStore) -> None:
        self.store = store

    _DIR_BY_KIND = {"student": "students", "teacher": "teachers"}

    def _dir(self, kind: str) -> Path:
        return self.store.root / "models" / self._DIR_BY_KIND[kind]

    def _path(self, kind: str, model_id: str) -> Path:
        return self._dir(kind) / f"{model_id}.json"

    def register(self, model_id: str, kind: str, *, state: str = "TRAINING",
                 run_id: str | None = None, recipe: dict | None = None,
                 checkpoint: str | None = None, metrics: dict | None = None) -> dict:
        if kind not in ("student", "teacher"):
            raise ModelError(f"invalid kind: {kind}")
        if state not in ModelState.__members__:
            raise ModelError(f"invalid state: {state}")
        rec = {
            "id": model_id,
            "kind": kind,
            "state": state,
            "run_id": run_id,
            "recipe": recipe or {},
            "checkpoint": checkpoint,
            "metrics": metrics or {},
            "created_at": datetime.now(timezone.utc).isoformat(),
            "history": [],
        }
        path = self._path(kind, model_id)
        if path.exists():
            raise ModelError(f"model already registered (immutable): {model_id}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        return rec

    def get(self, model_id: str, kind: str = "student") -> dict:
        p = self._path(kind, model_id)
        if not p.exists():
            raise ModelError(f"model not found: {model_id}")
        return json.loads(p.read_text(encoding="utf-8"))

    def list(self, kind: str | None = None) -> list[dict]:
        out = []
        for k in (["student", "teacher"] if kind is None else [kind]):
            d = self._dir(k)
            if d.is_dir():
                for f in sorted(d.glob("*.json")):
                    out.append(json.loads(f.read_text(encoding="utf-8")))
        return out

    def _set_state(self, kind: str, model_id: str, state: ModelState, note: str = "") -> dict:
        rec = self.get(model_id, kind)
        prev = rec["state"]
        rec["history"].append({
            "from": prev, "to": state.value, "ts": datetime.now(timezone.utc).isoformat(), "note": note,
        })
        rec["state"] = state.value
        self._path(kind, model_id).write_text(
            json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return rec

    def record_regression(self, model_id: str, kind: str, passed: bool, detail: dict) -> dict:
        rec = self.get(model_id, kind)
        rec["regression"] = {
            "passed": bool(passed), "detail": detail,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        self._path(kind, model_id).write_text(
            json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return rec

    def reject(self, model_id: str, kind: str = "student", note: str = "") -> dict:
        rec = self.get(model_id, kind)
        if rec["state"] == ModelState.REJECTED.value:
            return rec
        return self._set_state(kind, model_id, ModelState.REJECTED, note or "rejected")

    def promote(self, model_id: str, kind: str = "student", note: str = "") -> dict:
        rec = self.get(model_id, kind)
        cur = ModelState(rec["state"])
        if cur not in _PROMOTE_CHAIN:
            raise ModelError(f"cannot promote from {cur.value}")
        target = _PROMOTE_CHAIN[cur]
        # regression gate applies when promoting a teacher into VALIDATED+
        if (
            kind == "teacher"
            and target in (ModelState.VALIDATED, ModelState.RELEASED, ModelState.ACTIVE)
            and not rec.get("regression", {}).get("passed")
        ):
            raise ModelError(
                "teacher promotion to VALIDATED+ requires a PASSED regression gate "
                "(POST /api/models/{id}/regression first, PROJECT.md §1.25)"
            )
        return self._set_state(kind, model_id, target, note)

    def rollback(self, model_id: str, kind: str = "student", note: str = "") -> dict:
        rec = self.get(model_id, kind)
        if rec["state"] != ModelState.ACTIVE.value:
            raise ModelError(f"only ACTIVE can be rolled back (state={rec['state']})")
        # find most recent VALIDATED in history
        prev = next((h["from"] for h in reversed(rec["history"]) if h["from"] == ModelState.VALIDATED.value), None)
        if prev is None:
            raise ModelError("no previous VALIDATED state in history")
        return self._set_state(kind, model_id, ModelState(prev), note)