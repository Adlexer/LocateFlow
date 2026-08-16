"""Model registry tests (PROJECT.md §1.16-1.18)."""
import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.core.model_service import ModelError, ModelService
from app.execution.runtime import Runtime
from app.execution.scheduler import Scheduler
from app.storage.artifact_store import ArtifactStore
from app.storage.sqlite_index import SqliteIndex


def test_register_and_get(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    svc = ModelService(store)
    svc.register("yolo26s_tw_v3", "student", state="VALIDATED", metrics={"mAP50": 0.995})
    rec = svc.get("yolo26s_tw_v3")
    assert rec["state"] == "VALIDATED"
    assert rec["metrics"]["mAP50"] == 0.995
    assert (store.root / "models" / "students" / "yolo26s_tw_v3.json").exists()


def test_immutable_duplicate(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    svc = ModelService(store)
    svc.register("m1", "student")
    with pytest.raises(ModelError):
        svc.register("m1", "student")


def test_promote_chain(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    svc = ModelService(store)
    svc.register("m1", "student")
    svc.promote("m1")           # TRAINING -> CANDIDATE
    svc.promote("m1")           # CANDIDATE -> VALIDATED
    svc.promote("m1")           # VALIDATED -> RELEASED
    svc.promote("m1")           # RELEASED -> ACTIVE
    assert svc.get("m1")["state"] == "ACTIVE"
    with pytest.raises(ModelError):
        svc.promote("m1")       # ACTIVE has no next


def test_rollback_to_previous_validated(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    svc = ModelService(store)
    svc.register("m1", "student")
    svc.promote("m1"); svc.promote("m1")   # -> VALIDATED
    svc.promote("m1"); svc.promote("m1")   # -> ACTIVE
    svc.rollback("m1")
    assert svc.get("m1")["state"] == "VALIDATED"


def test_model_api(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    index = SqliteIndex(tmp_path / "index.sqlite")
    runtime = Runtime(wsl_available=False)
    scheduler = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    client = TestClient(create_app(store=store, index=index, runtime=runtime, scheduler=scheduler))
    r = client.post("/api/models", json={"id": "yolo26s_tw_v3", "kind": "student", "state": "VALIDATED", "metrics": {"mAP50": 0.995}})
    assert r.status_code == 201
    assert client.get("/api/models").json()[0]["id"] == "yolo26s_tw_v3"
    pr = client.post("/api/models/yolo26s_tw_v3/promote")
    assert pr.json()["state"] == "RELEASED"