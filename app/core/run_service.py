"""Run orchestration (PROJECT.md §1.10-1.13).

Run = reproducibility boundary. A run persists:
  runs/<run_id>/{run.json, state.json, artifacts/, logs/, metrics/, decisions/, report/}
Stages execute sequentially with idempotent fingerprints; GPU stages hold the
scheduler's GPU lock for the whole stage (cross-boundary authoritative).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from app.core.enums import RunState
from app.core.state_machine import RunStateMachine, TransitionError
from app.execution.runtime import Runtime
from app.execution.scheduler import Scheduler
from app.pipeline.stages.base import Stage, StageStatus
from app.pipeline.stages.crosscheck import CrossCheckStage
from app.pipeline.stages.sample import SampleStage
from app.pipeline.stages.teacher_annotate import TeacherAnnotateStage
from app.storage.artifact_store import ArtifactStore

_STAGE_TYPES: dict[str, type[Stage]] = {
    "SAMPLE": SampleStage,
    "TEACHER_ANNOTATE": TeacherAnnotateStage,
    "CROSSCHECK": CrossCheckStage,
}


class RunNotFoundError(KeyError):
    pass


class RunService:
    def __init__(self, store: ArtifactStore, runtime: Runtime, scheduler: Scheduler) -> None:
        self.store = store
        self.runtime = runtime
        self.scheduler = scheduler

    # ---- id generation (PROJECT.md §1.39: iter_0001) ----
    def _next_run_id(self) -> str:
        runs_root = self.store.root / "runs"
        runs_root.mkdir(parents=True, exist_ok=True)
        seen = 0
        for d in runs_root.iterdir():
            m = re.fullmatch(r"iter_(\d{4})", d.name)
            if m:
                seen = max(seen, int(m.group(1)))
        return f"iter_{seen + 1:04d}"

    # ---- create ----
    def create_run(
        self,
        project_id: str,
        *,
        stages: list[str],
        dataset_version: str | None = None,
        teacher_version: str | None = None,
        student_version: str | None = None,
        config: dict | None = None,
    ) -> dict:
        unknown = [s for s in stages if s not in _STAGE_TYPES]
        if unknown:
            raise ValueError(f"unknown stages: {unknown}")
        run_id = self._next_run_id()
        run_dir = self.store.run_dir(run_id)
        for sub in ("artifacts", "logs", "metrics", "decisions", "report"):
            (run_dir / sub).mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc).isoformat()
        run_meta = {
            "id": run_id,
            "project_id": project_id,
            "dataset_version": dataset_version,
            "teacher_version": teacher_version,
            "student_version": student_version,
            "stages": stages,
            "config": config or {},
            "created_at": now,
        }
        (run_dir / "run.json").write_text(
            json.dumps(run_meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self._write_state(run_id, RunState.CREATED, {})
        return run_meta

    # ---- state ----
    def _state_path(self, run_id: str) -> Path:
        return self.store.run_dir(run_id) / "state.json"

    def _write_state(self, run_id: str, state: RunState, stage_results: dict) -> None:
        payload = {
            "state": state.value,
            "stage_results": stage_results,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._state_path(run_id).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _read_state(self, run_id: str) -> dict:
        p = self._state_path(run_id)
        if not p.exists():
            raise RunNotFoundError(run_id)
        return json.loads(p.read_text(encoding="utf-8"))

    # ---- start ----
    def start(self, run_id: str) -> dict:
        run_meta = self._read_meta(run_id)
        state = self._read_state(run_id)
        if state["state"] not in (RunState.CREATED.value, RunState.FAILED.value):
            raise TransitionError(
                f"cannot start run {run_id} from state {state['state']}"
            )

        sm = RunStateMachine()
        sm.transition(RunState.QUEUED)
        sm.transition(RunState.RUNNING)
        stage_results: dict[str, dict] = {}
        ctx: dict = dict(run_meta.get("config") or {})
        # feed prior sample outputs into later stages via ctx
        for name in run_meta["stages"]:
            stage = _STAGE_TYPES[name](self.store, self.runtime, self.store.run_dir(run_id))
            inputs = dict(ctx)
            if stage.needs_gpu:
                with self.scheduler.gpu():
                    result = stage.run(inputs)
            else:
                result = stage.run(inputs)
            stage_results[name] = {
                "status": result.status,
                "error": result.error,
                "outputs": result.outputs,
            }
            if result.status == StageStatus.FAILED:
                self._write_state(run_id, RunState.FAILED, stage_results)
                return self.get(run_id)
            ctx.update(result.outputs)

        self._write_state(run_id, RunState.COMPLETED, stage_results)
        return self.get(run_id)

    # ---- read ----
    def _read_meta(self, run_id: str) -> dict:
        p = self.store.run_dir(run_id) / "run.json"
        if not p.exists():
            raise RunNotFoundError(run_id)
        return json.loads(p.read_text(encoding="utf-8"))

    def get(self, run_id: str) -> dict:
        meta = self._read_meta(run_id)
        state = self._read_state(run_id)
        return {**meta, **state}

    def list_runs(self) -> list[dict]:
        runs_root = self.store.root / "runs"
        out = []
        if runs_root.is_dir():
            for d in sorted(runs_root.iterdir()):
                if (d / "run.json").exists():
                    out.append(self.get(d.name))
        return out