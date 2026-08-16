"""Control Plane API tests (PROJECT.md §1.32, P0 acceptance prep)."""
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.storage.artifact_store import ArtifactStore
from app.storage.sqlite_index import SqliteIndex


def _client(tmp_path):
    store = ArtifactStore(tmp_path)
    index = SqliteIndex(tmp_path / "index" / "locateflow.sqlite")
    return TestClient(create_app(store=store, index=index))


def test_health(tmp_path):
    client = _client(tmp_path)
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "locateflow"


def test_project_create_and_list(tmp_path):
    client = _client(tmp_path)
    r = client.post(
        "/api/projects",
        json={
            "id": "elevator_two_wheel",
            "name": "Two-Wheel",
            "classes": [{"id": 0, "name": "scooter"}, {"id": 1, "name": "bicycle"}],
        },
    )
    assert r.status_code == 201
    got = client.get("/api/projects").json()
    assert len(got) == 1
    assert got[0]["id"] == "elevator_two_wheel"
    assert [c["name"] for c in got[0]["classes"]] == ["scooter", "bicycle"]


def test_dataset_register_and_list(tmp_path):
    client = _client(tmp_path)
    payload = {
        "dataset_id": "elevator_tw",
        "version": "v1",
        "project_id": "elevator_two_wheel",
        "purpose": "training",
        "classes": [{"id": 0, "name": "scooter"}],
        "images": [],
    }
    r = client.post("/api/datasets", json=payload)
    assert r.status_code == 201
    ds = client.get("/api/datasets").json()
    assert len(ds) == 1 and ds[0]["dataset_id"] == "elevator_tw" and ds[0]["version"] == "v1"


def test_dashboard_served(tmp_path):
    client = _client(tmp_path)
    r = client.get("/")
    assert r.status_code == 200
    assert "LocateFlow" in r.text