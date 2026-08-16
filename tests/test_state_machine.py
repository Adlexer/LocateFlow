"""Run state machine tests (PROJECT.md §1.11, §6.1)."""
import pytest

from app.core.enums import RunState
from app.core.state_machine import RunStateMachine, TransitionError


def test_main_path():
    sm = RunStateMachine()
    for st in [
        RunState.QUEUED,
        RunState.RUNNING,
        RunState.WAITING_REVIEW,
        RunState.REVIEWING,
        RunState.WAITING_TRAINING,
        RunState.TRAINING,
        RunState.EVALUATING,
        RunState.COMPLETED,
    ]:
        sm.transition(st)
    assert sm.state == RunState.COMPLETED
    assert sm.history[0] == RunState.CREATED


def test_failed_then_retry():
    sm = RunStateMachine()
    sm.transition(RunState.QUEUED)
    sm.transition(RunState.RUNNING)
    sm.transition(RunState.FAILED)
    assert sm.state == RunState.FAILED
    sm.transition(RunState.QUEUED)  # retry
    assert sm.state == RunState.QUEUED


def test_invalid_transition_raises():
    sm = RunStateMachine()
    with pytest.raises(TransitionError):
        sm.transition(RunState.COMPLETED)  # cannot jump from CREATED


def test_completed_is_terminal():
    sm = RunStateMachine()
    for st in [RunState.QUEUED, RunState.RUNNING, RunState.COMPLETED]:
        sm.transition(st)
    assert not sm.can_transition(RunState.FAILED)