"""Stage base (PROJECT.md §1.12-1.13): idempotent, resumable, auditable.

Each stage defines its own fingerprint (SHA256 of inputs+config); if the
recorded fingerprint matches, the stage is SKIPPED (no artifact pollution).
"""
from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from app.execution.runtime import Runtime
from app.storage.artifact_store import ArtifactStore


class StageStatus:
    SKIPPED = "SKIPPED"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"


@dataclass
class StageResult:
    status: str
    outputs: dict = field(default_factory=dict)
    error: str | None = None


def fingerprint(data: dict) -> str:
    canon = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


class Stage(ABC):
    """Base stage. Subclasses implement execute() and set name/needs_gpu."""

    name = "STAGE"
    needs_gpu = False

    def __init__(self, store: ArtifactStore, runtime: Runtime, run_dir: Path) -> None:
        self.store = store
        self.runtime = runtime
        self.run_dir = Path(run_dir)

    # ---- fingerprint / idempotency ----
    def _record_file(self) -> Path:
        return self.run_dir / "artifacts" / f"{self.name.lower()}.fingerprint.json"

    def stage_fingerprint(self, inputs: dict) -> str:
        return fingerprint({"stage": self.name, **inputs})

    def _read_record(self) -> dict | None:
        p = self._record_file()
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        return None

    def run(self, inputs: dict) -> StageResult:
        fp = self.stage_fingerprint(inputs)
        rec = self._read_record()
        if rec is not None and rec.get("fingerprint") == fp:
            return StageResult(status=StageStatus.SKIPPED, outputs=rec.get("outputs", {}))
        try:
            outputs = self.execute(inputs)
        except Exception as exc:  # surface as FAILED result, no artifact pollution
            return StageResult(status=StageStatus.FAILED, error=str(exc))
        p = self._record_file()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps({"fingerprint": fp, "outputs": outputs}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return StageResult(status=StageStatus.EXECUTED, outputs=outputs)

    @abstractmethod
    def execute(self, inputs: dict) -> dict:
        """Run the stage body and return output descriptors."""