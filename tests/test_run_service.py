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

def test_review_last_ends_waiting_review(tmp_path):
    """REVIEW as the final stage must end in WAITING_REVIEW (human gate)."""
    from app.pipeline.stages.review import build_review_manifest

    src = tmp_path / "pool"
    src.mkdir()
    (src / "a.jpg").write_bytes(b"x")
    svc, store = _service(tmp_path)
    run_dir = store.run_dir("iter_0001")
    sample = run_dir / "artifacts" / "sample"
    svc.create_run(
        "p",
        stages=["REVIEW"],
        config={"source_dir": str(src), "sample_dir": str(sample), "allow_loose_chain": True},
    )
    # fabricate sample+crosscheck so REVIEW can build a manifest
    sample.mkdir(parents=True, exist_ok=True)
    (sample / "a.jpg").write_bytes(b"x")
    cc = run_dir / "artifacts" / "crosscheck"
    cc.mkdir(parents=True)
    (cc / "worksheet.jsonl").write_text(
        '{"image": "a.jpg", "teacher_boxes": 0, "yolo_boxes": 0, "verdicts": []}\n',
        encoding="utf-8",
    )
    result = svc.start("iter_0001")
    assert result["state"] == "WAITING_REVIEW"

def test_stage_chain_rejects_reorder(tmp_path):
    svc, _ = _service(tmp_path)
    with pytest.raises(ValueError, match="乱序"):
        svc.create_run("p", stages=["BUILD_GT", "SAMPLE"], config={})


def test_stage_chain_rejects_missing_prereq(tmp_path):
    svc, _ = _service(tmp_path)
    with pytest.raises(ValueError, match="需要前置阶段 CROSSCHECK"):
        svc.create_run("p", stages=["REVIEW"], config={})
    with pytest.raises(ValueError, match="需要前置阶段 SAMPLE"):
        svc.create_run("p", stages=["TEACHER_ANNOTATE"], config={})


def test_stage_chain_config_fallback_ok(tmp_path):
    svc, _ = _service(tmp_path)
    # producer absent but config provides the needed key -> allowed
    svc.create_run("p", stages=["TEACHER_FEEDBACK"], config={"gt_dir": "C:/Data/x"})
    svc.create_run("p", stages=["TEACHER_TRAIN"], config={"recipe_path": "C:/Data/r.json"})


def test_stage_chain_valid_subsets_ok(tmp_path):
    svc, _ = _service(tmp_path)
    svc.create_run("p", stages=["EVALUATE"], config={})
    svc.create_run("p", stages=["YOLO_TRAIN"], config={})
    svc.create_run(
        "p",
        stages=["SAMPLE", "TEACHER_ANNOTATE", "CROSSCHECK", "REVIEW", "BUILD_GT"],
        config={},
    )
