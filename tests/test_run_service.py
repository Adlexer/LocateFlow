"""RunService tests (PROJECT.md §1.10-1.13)."""
import pytest

from app.core.run_service import RunNotFoundError, RunService
from app.core.state_machine import TransitionError
from app.execution.runtime import Runtime
from app.execution.scheduler import Scheduler
from app.storage.artifact_store import ArtifactStore


def _service(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    runtime = Runtime(wsl_available=False)
    scheduler = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    return RunService(store, runtime, scheduler), store


def test_create_run_persists(tmp_path):
    svc, store = _service(tmp_path)
    meta = svc.create_run("elevator_two_wheel", stages=["SAMPLE"])
    assert meta["id"] == "iter_0001"
    assert (store.run_dir("iter_0001") / "run.json").exists()
    assert (store.run_dir("iter_0001") / "state.json").exists()


def test_run_id_increments(tmp_path):
    svc, _ = _service(tmp_path)
    svc.create_run("p", stages=["SAMPLE"])
    meta2 = svc.create_run("p", stages=["SAMPLE"])
    assert meta2["id"] == "iter_0002"


def test_start_completes_sample_run(tmp_path):
    src = tmp_path / "pool"
    src.mkdir()
    for i in range(4):
        (src / f"i{i}.jpg").write_bytes(b"x")
    svc, store = _service(tmp_path)
    svc.create_run(
        "elevator_two_wheel",
        stages=["SAMPLE"],
        config={"source_dir": str(src), "count": 2, "seed": 7},
    )
    result = svc.start("iter_0001")
    assert result["state"] == "COMPLETED"
    assert result["stage_results"]["SAMPLE"]["status"] == "EXECUTED"
    assert (store.run_dir("iter_0001") / "artifacts" / "sample").is_dir()


def test_cannot_start_completed(tmp_path):
    src = tmp_path / "pool"
    src.mkdir()
    (src / "a.jpg").write_bytes(b"x")
    svc, _ = _service(tmp_path)
    svc.create_run("p", stages=["SAMPLE"], config={"source_dir": str(src), "count": 1})
    svc.start("iter_0001")
    with pytest.raises(TransitionError):
        svc.start("iter_0001")


def test_unknown_stage_rejected(tmp_path):
    svc, _ = _service(tmp_path)
    with pytest.raises(ValueError):
        svc.create_run("p", stages=["NOPE"])


def test_get_missing_raises(tmp_path):
    svc, _ = _service(tmp_path)
    with pytest.raises(RunNotFoundError):
        svc.get("iter_9999")