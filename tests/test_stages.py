"""Stage idempotency tests (PROJECT.md §1.13)."""
from app.execution.runtime import Runtime
from app.pipeline.stages.base import StageStatus
from app.pipeline.stages.sample import SampleStage
from app.storage.artifact_store import ArtifactStore


def _make_fixture(tmp_path, n=5):
    src = tmp_path / "pool"
    src.mkdir()
    for i in range(n):
        (src / f"img{i}.jpg").write_bytes(b"fake-image-" + str(i).encode())
    return src


def test_sample_stage_copies(tmp_path):
    src = _make_fixture(tmp_path)
    store = ArtifactStore(tmp_path / "store")
    run_dir = store.run_dir("iter_0001")
    run_dir.mkdir(parents=True, exist_ok=True)
    stage = SampleStage(store, Runtime(wsl_available=False), run_dir)
    res = stage.run({"source_dir": str(src), "count": 3, "seed": 1})
    assert res.status == StageStatus.EXECUTED
    assert res.outputs["count"] == 3
    out = run_dir / "artifacts" / "sample"
    assert len(list(out.glob("*.jpg"))) == 3


def test_sample_stage_idempotent_skip(tmp_path):
    src = _make_fixture(tmp_path)
    store = ArtifactStore(tmp_path / "store")
    run_dir = store.run_dir("iter_0001")
    run_dir.mkdir(parents=True, exist_ok=True)
    stage = SampleStage(store, Runtime(wsl_available=False), run_dir)
    inputs = {"source_dir": str(src), "count": 3, "seed": 1}
    assert stage.run(inputs).status == StageStatus.EXECUTED
    assert stage.run(inputs).status == StageStatus.SKIPPED  # fingerprint match
    # changing an input invalidates the fingerprint -> re-execute
    assert stage.run({**inputs, "count": 4}).status == StageStatus.EXECUTED