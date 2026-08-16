"""Review service + API tests (PROJECT.md §1.7-1.9, P2)."""
import json

import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.core.review_service import ReviewError, ReviewService
from app.core.run_service import RunService
from app.execution.runtime import Runtime
from app.execution.scheduler import Scheduler
from app.pipeline.stages.review import build_review_manifest, queue_priority
from app.storage.artifact_store import ArtifactStore
from app.storage.sqlite_index import SqliteIndex


def _make_run(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    src = tmp_path / "pool"
    src.mkdir()
    (src / "a.jpg").write_bytes(b"a")
    (src / "b.jpg").write_bytes(b"b")
    runtime = Runtime(wsl_available=False)
    scheduler = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    svc = RunService(store, runtime, scheduler)
    svc.create_run(
        "p", stages=["SAMPLE", "CROSSCHECK"],
        config={"source_dir": str(src), "count": 2, "seed": 1},
    )
    run_dir = store.run_dir("iter_0001")
    sample = run_dir / "artifacts" / "sample"
    sample.mkdir(parents=True, exist_ok=True)
    (sample / "a.jpg").write_bytes(b"a")
    (sample / "b.jpg").write_bytes(b"b")
    (sample / "classes.txt").write_text("electric scooter\nbicycle\n")
    cc = run_dir / "artifacts" / "crosscheck"
    cc.mkdir(parents=True)
    ws = [
        {"image": "a.jpg", "teacher_boxes": 1, "yolo_boxes": 1, "verdicts": [
            {"teacher": {"class": "electric scooter", "xyxy": [0.1, 0.1, 0.5, 0.5]},
             "yolo": {"class": "electric scooter", "xyxy": [0.12, 0.1, 0.52, 0.5], "conf": 0.9},
             "iou": 0.9, "verdict": "agree"}]},
        {"image": "b.jpg", "teacher_boxes": 1, "yolo_boxes": 1, "verdicts": [
            {"teacher": {"class": "bicycle", "xyxy": [0.2, 0.2, 0.6, 0.6]},
             "yolo": {"class": "electric scooter", "xyxy": [0.2, 0.2, 0.6, 0.6], "conf": 0.7},
             "iou": 0.9, "verdict": "class_mismatch"}]},
    ]
    (cc / "worksheet.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in ws), encoding="utf-8"
    )
    return store


def test_queue_priority():
    assert queue_priority([{"verdict": "class_mismatch"}]) == 0
    assert queue_priority([{"verdict": "teacher_only"}]) == 1
    assert queue_priority([{"verdict": "agree", "iou": 0.2}]) == 2
    assert queue_priority([{"verdict": "agree", "iou": 0.9}]) == 3


def test_manifest_build(tmp_path):
    store = _make_run(tmp_path)
    run_dir = store.run_dir("iter_0001")
    m = build_review_manifest("iter_0001", run_dir / "artifacts" / "sample", run_dir / "artifacts" / "crosscheck" / "worksheet.jsonl")
    assert m["notes"]["total_boxes"] == 2
    assert m["images"][0]["boxes"][0]["id"] == 1
    assert m["images"][1]["priority"] == 0  # class_mismatch


def test_review_lazy_build_and_decisions(tmp_path):
    store = _make_run(tmp_path)
    rv = ReviewService(store)
    rev = rv.get_review("iter_0001")
    assert rev["progress"]["total_boxes"] == 2
    assert rev["queue"][0] == "b.jpg"  # P0 first
    rv.submit_decision("iter_0001", {"image": "a.jpg", "box_id": 1, "decision": "accept"})
    rv.submit_decision("iter_0001", {"image": "b.jpg", "box_id": 2, "decision": "wrong_class"})
    rev2 = rv.get_review("iter_0001")
    assert rev2["progress"]["reviewed_boxes"] == 2
    assert rev2["decisions"]["1"] == "accept"
    assert rev2["decisions"]["2"] == "wrong_class"


def test_decision_validation(tmp_path):
    store = _make_run(tmp_path)
    rv = ReviewService(store)
    with pytest.raises(ReviewError):
        rv.submit_decision("iter_0001", {"image": "a.jpg", "box_id": 99, "decision": "accept"})
    with pytest.raises(ReviewError):
        rv.submit_decision("iter_0001", {"image": "zzz", "box_id": 1, "decision": "accept"})
    with pytest.raises(ReviewError):
        rv.submit_decision("iter_0001", {"image": "a.jpg", "box_id": 1, "decision": "nope"})


def test_add_decision(tmp_path):
    store = _make_run(tmp_path)
    rv = ReviewService(store)
    rv.submit_decision("iter_0001", {"image": "a.jpg", "decision": "add", "box": {"x1": 0.1, "y1": 0.1, "x2": 0.3, "y2": 0.3}})
    rev = rv.get_review("iter_0001")
    assert len(rev["missing"]) == 1


def test_review_api(tmp_path):
    store = _make_run(tmp_path)
    index = SqliteIndex(tmp_path / "index.sqlite")
    runtime = Runtime(wsl_available=False)
    scheduler = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    client = TestClient(create_app(store=store, index=index, runtime=runtime, scheduler=scheduler))
    r = client.get("/api/reviews/iter_0001")
    assert r.status_code == 200
    assert r.json()["progress"]["total_boxes"] == 2
    r2 = client.post("/api/reviews/iter_0001/decision", json={"image": "a.jpg", "box_id": 1, "decision": "accept"})
    assert r2.status_code == 200
    assert r2.json()["decisions"]["1"] == "accept"

def test_skip_decision(tmp_path):
    store = _make_run(tmp_path)
    rv = ReviewService(store)
    rv.submit_decision("iter_0001", {"image": "a.jpg", "box_id": 1, "decision": "skip"})
    rev = rv.get_review("iter_0001")
    assert rev["decisions"]["1"] == "skip"
    assert rev["progress"]["reviewed_boxes"] == 0  # skip not counted as reviewed


def test_empty_image_decision(tmp_path):
    store = _make_run(tmp_path)
    rv = ReviewService(store)
    rv.submit_decision("iter_0001", {"image": "a.jpg", "decision": "empty_image"})
    rev = rv.get_review("iter_0001")
    assert rev["decisions"]["1"] == "delete"
    assert rev["empty_images"] == ["a.jpg"]


def test_add_decision_with_class(tmp_path):
    store = _make_run(tmp_path)
    rv = ReviewService(store)
    rv.submit_decision(
        "iter_0001",
        {"image": "a.jpg", "decision": "add",
         "box": {"x1": 0.1, "y1": 0.1, "x2": 0.3, "y2": 0.3, "class": "bicycle"}},
    )
    rev = rv.get_review("iter_0001")
    assert rev["missing"][0]["class"] == "bicycle"
    assert rev["missing"][0]["x1"] == 0.1
