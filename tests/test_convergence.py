"""Convergence + auto report tests (PROJECT.md §1.22, §1.35-1.38, P5)."""
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.core.convergence import ConvergenceService, evaluate, run_round_data
from app.core.report_service import ReportService
from app.execution.runtime import Runtime
from app.execution.scheduler import Scheduler
from app.storage.artifact_store import ArtifactStore
from app.storage.sqlite_index import SqliteIndex


def _round(rid, tb=600, agree=580, mismatch=5, corrections=20, reviewed=600):
    return {
        "round_id": rid, "teacher_boxes": tb, "agree": agree, "mismatch": mismatch,
        "teacher_only": 10, "yolo_only": 5, "corrections": corrections, "reviewed_boxes": reviewed,
    }


def test_not_converged():
    r = evaluate([_round("r1", agree=190, tb=344), _round("r2")])
    assert r["status"] == "NOT_CONVERGED"


def test_converged_requires_two_consecutive():
    rounds = [_round("r1"), _round("r2")]
    r = evaluate(rounds)
    assert r["status"] == "CONVERGED"
    assert r["consecutive_passes"] == 2
    # break the streak: an older non-passing round must not matter
    rounds2 = [_round("r0", agree=100, tb=344), _round("r1"), _round("r2")]
    assert evaluate(rounds2)["status"] == "CONVERGED"


def test_window_under_500_fails():
    r = evaluate([_round("r1", tb=400, agree=390), _round("r2", tb=400, agree=390)])
    assert r["status"] == "NOT_CONVERGED"


def test_run_round_data_agreement_and_correction():
    cc = {"teacher_boxes": 344, "agree": 190, "class_mismatch": 40, "teacher_only": 114, "yolo_only": 49}
    dec = {"decisions": {"1": "accept", "2": "delete", "3": "wrong_class"}, "missing": [{"image": "a"}]}
    rd = run_round_data("iter_0003", cc, dec)
    assert rd["agree"] == 190 and rd["teacher_boxes"] == 344
    assert rd["corrections"] == 3 and rd["reviewed_boxes"] == 4  # delete+wrong+missing / accept+delete+wrong+missing


def test_convergence_from_runs(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    # fabricate two runs with crosscheck+decisions
    for i, rid in enumerate(["iter_0001", "iter_0002"]):
        d = store.run_dir(rid)
        cc = d / "artifacts" / "crosscheck"
        cc.mkdir(parents=True, exist_ok=True)
        (cc / "crosscheck.json").write_text(
            '{"teacher_boxes": 600, "agree": 580, "class_mismatch": 5, "teacher_only": 10, "yolo_only": 5}',
            encoding="utf-8",
        )
        dec = d / "decisions"
        dec.mkdir(parents=True, exist_ok=True)
        (dec / "decisions.json").write_text(
            '{"decisions": {"1": "accept", "2": "accept"}, "missing": []}', encoding="utf-8"
        )
    svc = ConvergenceService(store)
    res = svc.evaluate_runs()
    assert res["status"] == "CONVERGED"
    assert len(res["rounds"]) == 2


def test_report_generation(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    rp = ReportService(store)
    paths = rp.generate()
    for k in ("progress_report", "result_report", "INDEX"):
        assert (tmp_path / "store" / "reports" / "platform" / f"{k}.md").exists()
    text = (tmp_path / "store" / "reports" / "platform" / "progress_report.md").read_text(encoding="utf-8")
    assert "NOT_CONVERGED" in text or "CONVERGED" in text


def test_convergence_api(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    index = SqliteIndex(tmp_path / "index.sqlite")
    runtime = Runtime(wsl_available=False)
    scheduler = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    client = TestClient(create_app(store=store, index=index, runtime=runtime, scheduler=scheduler))
    r = client.get("/api/convergence")
    assert r.status_code == 200
    assert r.json()["status"] in ("CONVERGED", "NOT_CONVERGED")
    g = client.post("/api/reports/generate")
    assert g.status_code == 200
    assert (tmp_path / "store" / "reports" / "platform" / "INDEX.md").exists()