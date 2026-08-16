"""Regression gate + teacher promote gate tests (PROJECT.md §1.25, P4)."""
import pytest

from app.core.model_service import ModelError, ModelService
from app.core.regression_gate import teacher_regression_pass
from app.storage.artifact_store import ArtifactStore


def test_gate_pass_within_tolerance():
    ok, detail = teacher_regression_pass(
        {"f1": 0.78, "recall": 0.95},
        {"f1": 0.75, "recall": 0.94},
    )
    assert ok
    assert detail["f1"]["delta"] >= 0


def test_gate_fail_on_forgetting():
    ok, detail = teacher_regression_pass(
        {"f1": 0.60, "recall": 0.95},
        {"f1": 0.75, "recall": 0.94},
    )
    assert not ok
    assert detail["f1"]["passed"] is False


def test_gate_lower_is_better():
    ok, _ = teacher_regression_pass(
        {"latency_ms": 1500}, {"latency_ms": 2000}
    )
    assert ok
    ok2, _ = teacher_regression_pass(
        {"latency_ms": 2500}, {"latency_ms": 2000}
    )
    assert not ok2


def test_teacher_promote_requires_regression(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    svc = ModelService(store)
    svc.register("locateanything_tw_v1", "teacher")
    svc.promote("locateanything_tw_v1", "teacher")  # TRAINING -> CANDIDATE (allowed)
    with pytest.raises(ModelError):
        svc.promote("locateanything_tw_v1", "teacher")  # CANDIDATE -> VALIDATED blocked


def test_teacher_promote_after_gate(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    svc = ModelService(store)
    svc.register("locateanything_tw_v1", "teacher")
    svc.promote("locateanything_tw_v1", "teacher")  # -> CANDIDATE
    ok, detail = teacher_regression_pass({"f1": 0.78}, {"f1": 0.75})
    svc.record_regression("locateanything_tw_v1", "teacher", ok, detail)
    rec = svc.promote("locateanything_tw_v1", "teacher")  # -> VALIDATED
    assert rec["state"] == "VALIDATED"