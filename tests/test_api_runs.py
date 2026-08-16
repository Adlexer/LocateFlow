"""Control Plane runs API tests (PROJECT.md §1.32)."""
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.execution.runtime import Runtime
from app.execution.scheduler import Scheduler
from app.storage.artifact_store import ArtifactStore
from app.storage.sqlite_index import SqliteIndex


def _client(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    index = SqliteIndex(tmp_path / "index" / "locateflow.sqlite")
    runtime = Runtime(wsl_available=False)
    scheduler = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    return TestClient(create_app(store=store, index=index, runtime=runtime, scheduler=scheduler)), store


def test_run_lifecycle(tmp_path):
    client, store = _client(tmp_path)
    src = tmp_path / "pool"
    src.mkdir()
    for i in range(4):
        (src / f"i{i}.jpg").write_bytes(b"x")
    r = client.post(
        "/api/runs",
        json={
            "project_id": "elevator_two_wheel",
            "stages": ["SAMPLE"],
            "config": {"source_dir": str(src), "count": 2, "seed": 7},
        },
    )
    assert r.status_code == 201
    run_id = r.json()["id"]
    s = client.post(f"/api/runs/{run_id}/start")
    assert s.status_code == 200
    body = s.json()
    assert body["state"] == "COMPLETED"
    assert body["stage_results"]["SAMPLE"]["status"] == "EXECUTED"
    got = client.get(f"/api/runs/{run_id}").json()
    assert got["id"] == run_id
    assert len(client.get("/api/runs").json()) == 1


def test_run_unknown_stage_422(tmp_path):
    client, _ = _client(tmp_path)
    r = client.post("/api/runs", json={"project_id": "p", "stages": ["NOPE"]})
    assert r.status_code == 422


def test_run_not_found_404(tmp_path):
    client, _ = _client(tmp_path)
    assert client.get("/api/runs/iter_9999").status_code == 404