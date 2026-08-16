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

def test_run_control_actions(tmp_path):
    client, store = _client(tmp_path)
    r = client.post("/api/runs", json={"project_id": "p", "stages": ["SAMPLE"],
                                       "config": {"source_dir": str(tmp_path), "count": 1, "seed": 1}})
    run_id = r.json()["id"]
    # cancel from CREATED
    c = client.post(f"/api/runs/{run_id}/cancel")
    assert c.status_code == 200 and c.json()["state"] == "CANCELLED"
    # cancel again -> 409 (terminal)
    assert client.post(f"/api/runs/{run_id}/cancel").status_code == 409
    # pause on CANCELLED -> 409 with honest message
    assert client.post(f"/api/runs/{run_id}/pause").status_code == 409
    # force FAILED on disk, then retry -> QUEUED
    import json
    state_path = store.run_dir(run_id) / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["state"] = "FAILED"
    state_path.write_text(json.dumps(state), encoding="utf-8")
    retry = client.post(f"/api/runs/{run_id}/retry")
    assert retry.status_code == 200 and retry.json()["state"] == "QUEUED"
    # force FAILED again, then rollback -> ROLLED_BACK
    state["state"] = "FAILED"
    state_path.write_text(json.dumps(state), encoding="utf-8")
    rb = client.post(f"/api/runs/{run_id}/rollback")
    assert rb.status_code == 200 and rb.json()["state"] == "ROLLED_BACK"


def test_run_aux_endpoints(tmp_path):
    client, store = _client(tmp_path)
    assert client.get("/api/settings").status_code == 200
    assert client.get("/api/settings").json()["service"] == "locateflow"
    r = client.post("/api/runs", json={"project_id": "p", "stages": ["SAMPLE"],
                                       "config": {"source_dir": str(tmp_path), "count": 1, "seed": 1}})
    run_id = r.json()["id"]
    run_dir = store.run_dir(run_id)
    (run_dir / "logs" / "stage.log").write_text("hello world\n", encoding="utf-8")
    (run_dir / "metrics" / "eval.json").write_text('{"mAP50": 0.99}', encoding="utf-8")
    logs = client.get(f"/api/runs/{run_id}/logs")
    assert logs.status_code == 200 and logs.json()["files"][0]["tail"].startswith("hello")
    assert client.get(f"/api/runs/{run_id}/metrics").status_code == 200
    assert client.get(f"/api/runs/{run_id}/artifacts").status_code == 200
    # invalid run_id guard
    assert client.get("/api/runs/..%2F..%2Fetc/logs").status_code in (400, 404)



def test_create_run_rejects_reordered_stages_422(tmp_path):
    client, _ = _client(tmp_path)
    r = client.post("/api/runs", json={"project_id": "p", "stages": ["BUILD_GT", "SAMPLE"]})
    assert r.status_code == 422
    assert "乱序" in r.json()["detail"]


def test_create_run_rejects_missing_prereq_422(tmp_path):
    client, _ = _client(tmp_path)
    r = client.post("/api/runs", json={"project_id": "p", "stages": ["REVIEW"]})
    assert r.status_code == 422
    assert "需要前置阶段 CROSSCHECK" in r.json()["detail"]


def test_promote_gt_registers_dataset_version(tmp_path):
    client, store = _client(tmp_path)
    # create a run and fabricate BUILD_GT artifacts
    r = client.post("/api/runs", json={
        "project_id": "elevator_two_wheel",
        "dataset_version": "tw_hgt_v1",
        "stages": ["REVIEW"],
        "config": {"allow_loose_chain": True},
    })
    run_id = r.json()["id"]
    gt = store.run_dir(run_id) / "artifacts" / "gt"
    gt.mkdir(parents=True)
    (gt / "classes.txt").write_text("electric scooter\nbicycle\n", encoding="utf-8")
    (gt / "a.jpg").write_bytes(b"fake")
    (gt / "a.txt").write_text("0 0.5 0.5 0.4 0.4\n1 0.2 0.2 0.1 0.1\n", encoding="utf-8")
    (gt / "gt_summary.json").write_text('{"gt_boxes": 2}', encoding="utf-8")
    # register a parent dataset so run.dataset_version resolves
    client.post("/api/datasets", json={
        "dataset_id": "tw_hgt", "version": "v1", "project_id": "elevator_two_wheel",
        "purpose": "gt_training", "classes": [], "images": [],
    })
    resp = client.post(f"/api/runs/{run_id}/promote-gt", json={
        "dataset_id": "tw_hgt_gt", "version": "v1", "purpose": "gt_training",
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["images"] == 1 and body["boxes"] == 2
    assert body["parent"] == {"dataset_id": "tw_hgt", "version": "v1"}
    # manifest persisted with data_root + image inventory
    manifest_path = body["manifest_path"]
    import json as _json
    m = _json.loads(open(manifest_path, encoding="utf-8").read())
    assert m["data_root"].endswith("artifacts" + "\\" + "gt") or m["data_root"].endswith("/gt")
    assert len(m["images"]) == 1 and len(m["images"][0]["annotations"]) == 2
    # now visible via datasets list
    assert client.get("/api/datasets").json()
