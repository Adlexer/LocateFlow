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
from app.pipeline.stages.build_gt import BuildGTStage
from app.pipeline.stages.crosscheck import CrossCheckStage
from app.pipeline.stages.evaluate import EvaluateStage
from app.pipeline.stages.review import ReviewStage
from app.pipeline.stages.teacher_feedback import TeacherFeedbackStage
from app.pipeline.stages.teacher_train import TeacherTrainStage
from app.pipeline.stages.yolo_train import YOLOTrainStage
from app.pipeline.stages.sample import SampleStage
from app.pipeline.stages.teacher_annotate import TeacherAnnotateStage
from app.storage.artifact_store import ArtifactStore

_STAGE_TYPES: dict[str, type[Stage]] = {
    "SAMPLE": SampleStage,
    "TEACHER_ANNOTATE": TeacherAnnotateStage,
    "CROSSCHECK": CrossCheckStage,
    "REVIEW": ReviewStage,
    "BUILD_GT": BuildGTStage,
    "YOLO_TRAIN": YOLOTrainStage,
    "EVALUATE": EvaluateStage,
    "TEACHER_FEEDBACK": TeacherFeedbackStage,
    "TEACHER_TRAIN": TeacherTrainStage,
}


# Canonical pipeline order (PROJECT.md §1.12). Runs may select any ordered
# subsequence (e.g. [EVALUATE] alone, or SAMPLE..BUILD_GT), but never reorder.
_CANONICAL_ORDER: list[str] = [
    "SAMPLE", "TEACHER_ANNOTATE", "CROSSCHECK", "REVIEW", "BUILD_GT",
    "YOLO_TRAIN", "EVALUATE", "TEACHER_FEEDBACK", "TEACHER_TRAIN",
]

# Stage prerequisite map: stage -> [(producer_stage, config_key_fallback | None)].
# config_key_fallback means the input can come from run config instead of the
# producer stage's output. None means the producer MUST run in this same run
# (the stage reads run-local artifacts, e.g. review worksheet / decisions).
_STAGE_REQUIRES: dict[str, list[tuple[str, str | None]]] = {
    "TEACHER_ANNOTATE": [("SAMPLE", "sample_dir")],
    "CROSSCHECK": [("SAMPLE", "sample_dir")],
    "REVIEW": [("CROSSCHECK", None)],
    "BUILD_GT": [("REVIEW", None)],
    "TEACHER_FEEDBACK": [("BUILD_GT", "gt_dir")],
    "TEACHER_TRAIN": [("TEACHER_FEEDBACK", "recipe_path")],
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

    # ---- stage chain validation (PROJECT.md §1.12) ----
    def _validate_stage_chain(self, stages: list[str], config: dict) -> None:
        """Reject unknown stages, out-of-order chains, and missing prerequisites.

        Skipping is allowed (any ordered subsequence); reordering or selecting a
        stage without its producer (unless config provides the needed key) fails
        fast with a clear message instead of a mid-run KeyError.
        """
        unknown = [s for s in stages if s not in _STAGE_TYPES]
        if unknown:
            raise ValueError(f"unknown stages: {unknown}")
        order = {s: i for i, s in enumerate(_CANONICAL_ORDER)}
        idxs = [order[s] for s in stages]
        if idxs != sorted(idxs):
            raise ValueError(
                "stages 必须按规范顺序 SAMPLE → TEACHER_ANNOTATE → CROSSCHECK → "
                "REVIEW → BUILD_GT → YOLO_TRAIN → EVALUATE → TEACHER_FEEDBACK → "
                f"TEACHER_TRAIN；当前乱序: {stages}"
            )
        selected = set(stages)
        # Power-user escape hatch: allow_loose_chain=true skips prerequisite
        # checks (e.g. re-reviewing a run whose crosscheck artifacts already
        # exist). Order is ALWAYS enforced.
        if not config.get("allow_loose_chain"):
            for s in stages:
                for producer, key in _STAGE_REQUIRES.get(s, []):
                    if producer in selected:
                        continue
                    if key and key in config:
                        continue
                    hint = f"（或由 config 提供 {key}）" if key else ""
                    raise ValueError(
                        f"阶段 {s} 需要前置阶段 {producer}{hint}，请先勾选 {producer} 或补充 config"
                    )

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
        self._validate_stage_chain(stages, config or {})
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

    @staticmethod
    def _final_state(stages: list[str], stage_results: dict) -> RunState:
        """REVIEW-gated runs end in WAITING_REVIEW until GT is built (§1.11/1.12)."""
        done = (StageStatus.EXECUTED, StageStatus.SKIPPED)
        if "REVIEW" in stages and stage_results.get("BUILD_GT", {}).get("status") not in done:
            return RunState.WAITING_REVIEW
        return RunState.COMPLETED

    # ---- start / continue ----
    def start(self, run_id: str, stages: list[str] | None = None) -> dict:
        run_meta = self._read_meta(run_id)
        state = self._read_state(run_id)
        final_stages = stages or run_meta["stages"]
        self._validate_stage_chain(final_stages, run_meta.get("config") or {})

        allowed = {
            RunState.CREATED.value,
            RunState.FAILED.value,
            RunState.WAITING_REVIEW.value,
            RunState.REVIEWING.value,
        }
        if state["state"] not in allowed:
            raise TransitionError(
                f"cannot start run {run_id} from state {state['state']}"
            )

        stage_results: dict[str, dict] = dict(state.get("stage_results", {}))
        done = (StageStatus.EXECUTED, StageStatus.SKIPPED)
        pending = [
            s for s in final_stages
            if stage_results.get(s, {}).get("status") not in done
        ]
        if not pending:
            self._write_state(run_id, self._final_state(final_stages, stage_results), stage_results)
            return self.get(run_id)

        # reconstruct ctx from config + prior stage outputs
        ctx: dict = dict(run_meta.get("config") or {})
        for s in final_stages:
            if stage_results.get(s, {}).get("status") in done:
                ctx.update(stage_results[s].get("outputs", {}))

        current_state = (
            RunState.REVIEWING if state["state"] in (
                RunState.WAITING_REVIEW.value, RunState.REVIEWING.value
            ) else RunState.RUNNING
        )
        for name in pending:
            stage = _STAGE_TYPES[name](self.store, self.runtime, self.store.run_dir(run_id))
            if stage.needs_gpu:
                with self.scheduler.gpu():
                    result = stage.run(ctx)
            else:
                result = stage.run(ctx)
            stage_results[name] = {
                "status": result.status,
                "error": result.error,
                "outputs": result.outputs,
            }
            if result.status == StageStatus.FAILED:
                self._write_state(run_id, RunState.FAILED, stage_results)
                return self.get(run_id)
            ctx.update(result.outputs)
            # human-in-the-loop pause: after REVIEW, wait for decisions
            if name == "REVIEW" and name != final_stages[-1]:
                self._write_state(run_id, RunState.WAITING_REVIEW, stage_results)
                return self.get(run_id)

        self._write_state(run_id, self._final_state(final_stages, stage_results), stage_results)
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

    # ---- explicit control transitions (PROJECT.md §1.31 console actions) ----
    def transition(self, run_id: str, target: str, note: str = "") -> dict:
        """Apply a validated state-machine transition (cancel/retry/rollback).

        Only transitions allowed by RunStateMachine are persisted; anything else
        raises TransitionError so the UI surfaces the honest reason.
        """
        state = self._read_state(run_id)
        sm = RunStateMachine(RunState(state["state"]))
        sm.transition(RunState(target))
        self._write_state(run_id, RunState(target), state.get("stage_results", {}))
        return self.get(run_id)
