"""Run State Machine (PROJECT.md §1.11).

Standard path:
CREATED -> QUEUED -> RUNNING -> WAITING_REVIEW -> REVIEWING ->
WAITING_TRAINING -> TRAINING -> EVALUATING -> COMPLETED
Abnormal: FAILED / CANCELLED / ROLLED_BACK. FAILED allows retry.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.core.enums import RunState

_TRANSITIONS: dict[RunState, set[RunState]] = {
    RunState.CREATED: {RunState.QUEUED, RunState.CANCELLED, RunState.FAILED},
    RunState.QUEUED: {RunState.RUNNING, RunState.CANCELLED, RunState.FAILED},
    RunState.RUNNING: {
        RunState.WAITING_REVIEW,
        RunState.WAITING_TRAINING,
        RunState.EVALUATING,
        RunState.COMPLETED,
        RunState.FAILED,
        RunState.CANCELLED,
    },
    RunState.WAITING_REVIEW: {RunState.REVIEWING, RunState.FAILED, RunState.CANCELLED},
    RunState.REVIEWING: {
        RunState.WAITING_TRAINING,
        RunState.COMPLETED,
        RunState.FAILED,
        RunState.CANCELLED,
    },
    RunState.WAITING_TRAINING: {RunState.TRAINING, RunState.FAILED, RunState.CANCELLED},
    RunState.TRAINING: {RunState.EVALUATING, RunState.FAILED, RunState.CANCELLED},
    RunState.EVALUATING: {RunState.COMPLETED, RunState.FAILED, RunState.CANCELLED},
    RunState.COMPLETED: set(),
    RunState.FAILED: {RunState.QUEUED, RunState.RUNNING, RunState.ROLLED_BACK},  # retry / rollback
    RunState.CANCELLED: set(),
    RunState.ROLLED_BACK: set(),
}


class TransitionError(ValueError):
    """Raised on an invalid state transition."""


@dataclass
class RunStateMachine:
    state: RunState = RunState.CREATED
    history: list[RunState] = field(default_factory=list)

    def transition(self, target: RunState) -> None:
        allowed = _TRANSITIONS[self.state]
        if target not in allowed:
            raise TransitionError(
                f"invalid transition {self.state.value} -> {target.value}"
            )
        self.history.append(self.state)
        self.state = target

    def can_transition(self, target: RunState) -> bool:
        return target in _TRANSITIONS[self.state]

    def reset(self) -> None:
        self.state = RunState.CREATED
        self.history = []