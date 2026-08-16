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

def test_yolo_train_resolve_data_yaml_defaults_to_gt(tmp_path):
    from app.pipeline.stages.yolo_train import resolve_data_yaml

    gt = tmp_path / "gt"
    gt.mkdir()
    (gt / "data.yaml").write_text("path: gt\n", encoding="utf-8")
    # config missing data_yaml -> falls back to BUILD_GT output
    assert resolve_data_yaml({"gt_dir": str(gt)}) == str(gt / "data.yaml")
    # explicit config wins
    assert resolve_data_yaml({"gt_dir": str(gt), "data_yaml": "C:/custom/data.yaml"}) == "C:/custom/data.yaml"
    # no gt, no config -> clear error
    import pytest
    with pytest.raises(FileNotFoundError, match="data_yaml"):
        resolve_data_yaml({})
