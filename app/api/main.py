"""Control Plane API skeleton (PROJECT.md §1.32) — Phase P0.

UI / CLI / Agent are all clients of this API and must not bypass it to
touch run state or artifacts directly (§1.2 Layer 3, design principle #8/#9).
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from fastapi import HTTPException

from app.core.review_service import ReviewError, ReviewService
from app.core.convergence import ConvergenceService
from app.core.model_service import ModelError, ModelService
from app.core.report_service import ReportService
from app.core.run_service import RunNotFoundError, RunService
from app.core.state_machine import TransitionError
from app.execution.runtime import Runtime
from app.execution.scheduler import GpuBusyError, Scheduler
from app.storage.artifact_store import ArtifactStore
from app.storage.manifest import ClassDef, DatasetManifest
from app.storage.sqlite_index import SqliteIndex

SERVICE_VERSION = "0.1.0"


class ProjectCreate(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9_]+$", description="e.g. elevator_two_wheel")
    name: str
    classes: list[ClassDef] = Field(default_factory=list)
    description: str = ""


class ModelCreate(BaseModel):
    id: str
    kind: str = "student"
    state: str = "TRAINING"
    run_id: str | None = None
    recipe: dict | None = None
    checkpoint: str | None = None
    metrics: dict | None = None


class ReviewDecision(BaseModel):
    image: str
    box_id: int | None = None
    decision: str
    reason: str | None = None
    box: dict | None = None


class RunStart(BaseModel):
    stages: list[str] | None = None


class RunCreate(BaseModel):
    project_id: str
    stages: list[str] = Field(default_factory=lambda: ["SAMPLE", "TEACHER_ANNOTATE", "CROSSCHECK"])
    dataset_version: str | None = None
    teacher_version: str | None = None
    student_version: str | None = None
    config: dict = Field(default_factory=dict)


def _dashboard_html() -> str:
    return """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>LocateFlow Dashboard</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #f5f6f8; color: #1c1e21; }
  header { background: #101418; color: #fff; padding: 16px 24px; }
  header h1 { margin: 0; font-size: 18px; }
  main { max-width: 960px; margin: 24px auto; padding: 0 16px; }
  section { background: #fff; border: 1px solid #e3e6ea; border-radius: 8px; padding: 16px 20px; margin-bottom: 16px; }
  h2 { font-size: 15px; margin: 0 0 8px; }
  .status-ok { color: #1a7f37; font-weight: 600; }
  table { border-collapse: collapse; width: 100%; font-size: 13px; }
  th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #eee; }
  th { color: #656d76; font-weight: 600; }
  code { background: #f0f2f4; padding: 1px 5px; border-radius: 4px; }
</style>
</head>
<body>
<header><h1>LocateFlow Dashboard <span style="font-weight:400;font-size:12px;opacity:.7">v0.1.0 (P0 skeleton)</span></h1></header>
<main>
  <section><h2>Control Plane</h2><p id="health">loading…</p></section>
  <section><h2>Projects</h2><table><thead><tr><th>ID</th><th>Name</th><th>Classes</th><th>Created</th></tr></thead><tbody id="projects"></tbody></table></section>
  <section><h2>Datasets</h2><table><thead><tr><th>Dataset</th><th>Version</th><th>Purpose</th><th>Manifest</th></tr></thead><tbody id="datasets"></tbody></table></section>
  <section><h2>API</h2><p>CLI / Agent 客户端均通过 <code>/api/*</code> 访问（PROJECT.md §1.32）。</p></section>
</main>
<script>
async function get(url) { const r = await fetch(url); if (!r.ok) throw new Error(url + " " + r.status); return r.json(); }
(async () => {
  try { const h = await get("/api/health"); document.getElementById("health").innerHTML =
        '<span class="status-ok">ok</span> — ' + h.service + " v" + h.version; }
  catch (e) { document.getElementById("health").textContent = "unreachable: " + e.message; }
  try {
    const ps = await get("/api/projects");
    document.getElementById("projects").innerHTML = ps.length
      ? ps.map(p => "<tr><td><code>" + p.id + "</code></td><td>" + p.name + "</td><td>" +
        (p.classes || []).map(c => c.name).join(", ") + "</td><td>" + p.created_at + "</td></tr>").join("")
      : "<tr><td colspan=4>（暂无项目，POST /api/projects 创建）</td></tr>";
  } catch (e) { /* ignore */ }
  try {
    const ds = await get("/api/datasets");
    document.getElementById("datasets").innerHTML = ds.length
      ? ds.map(d => "<tr><td><code>" + d.dataset_id + "</code></td><td>" + d.version + "</td><td>" +
        d.purpose + "</td><td><code>" + d.manifest_path + "</code></td></tr>").join("")
      : "<tr><td colspan=4>（暂无数据集，POST /api/datasets 注册 Manifest）</td></tr>";
  } catch (e) { /* ignore */ }
})();
</script>
</body>
</html>
"""


def create_app(
    store: ArtifactStore | None = None,
    index: SqliteIndex | None = None,
    runtime: Runtime | None = None,
    scheduler: Scheduler | None = None,
    run_service: RunService | None = None,
) -> FastAPI:
    root = Path.cwd()
    store = store or ArtifactStore(root)
    index = index or SqliteIndex(root / "index" / "locateflow.sqlite")
    runtime = runtime or Runtime()
    scheduler = scheduler or Scheduler(root / "index" / "gpu.lock")
    run_service = run_service or RunService(store, runtime, scheduler)
    review_service = ReviewService(store)
    model_service = ModelService(store)
    convergence_service = ConvergenceService(store)
    report_service = ReportService(store, model_service)

    app = FastAPI(title="LocateFlow Control Plane", version=SERVICE_VERSION)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "service": "locateflow", "version": SERVICE_VERSION}

    @app.get("/api/projects")
    def list_projects() -> list[dict]:
        return index.list_projects()

    @app.post("/api/projects", status_code=201)
    def create_project(body: ProjectCreate) -> dict:
        index.upsert_project(body.id, body.name, [c.model_dump() for c in body.classes])
        return {
            "id": body.id,
            "name": body.name,
            "classes": [c.model_dump() for c in body.classes],
            "description": body.description,
        }

    @app.get("/api/datasets")
    def list_datasets() -> list[dict]:
        return index.list_datasets()

    @app.get("/api/runs")
    def list_runs() -> list[dict]:
        return run_service.list_runs()

    @app.post("/api/runs", status_code=201)
    def create_run(body: RunCreate) -> dict:
        try:
            return run_service.create_run(
                body.project_id,
                stages=body.stages,
                dataset_version=body.dataset_version,
                teacher_version=body.teacher_version,
                student_version=body.student_version,
                config=body.config,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/runs/{run_id}/start")
    def start_run(run_id: str, body: RunStart | None = None) -> dict:
        try:
            return run_service.start(run_id, stages=body.stages if body else None)
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        except TransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except GpuBusyError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict:
        try:
            return run_service.get(run_id)
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc

    @app.get("/api/reviews/{run_id}")
    def get_review(run_id: str) -> dict:
        try:
            return review_service.get_review(run_id)
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        except ReviewError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/api/convergence")
    def get_convergence() -> dict:
        return convergence_service.evaluate_runs()

    @app.post("/api/reports/generate")
    def generate_reports() -> dict:
        return report_service.generate()

    @app.get("/api/models")
    def list_models(kind: str | None = None) -> list[dict]:
        return model_service.list(kind)

    @app.post("/api/models", status_code=201)
    def register_model(body: ModelCreate) -> dict:
        try:
            return model_service.register(
                body.id, body.kind, state=body.state, run_id=body.run_id,
                recipe=body.recipe, checkpoint=body.checkpoint, metrics=body.metrics,
            )
        except ModelError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/api/models/{model_id}")
    def get_model(model_id: str, kind: str = "student") -> dict:
        try:
            return model_service.get(model_id, kind)
        except ModelError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/models/{model_id}/regression")
    def regression_model(model_id: str, kind: str = "student", body: dict | None = None) -> dict:
        payload = body or {}
        try:
            return model_service.record_regression(model_id, kind, bool(payload.get("passed")), payload.get("detail") or {})
        except ModelError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/models/{model_id}/reject")
    def reject_model(model_id: str, kind: str = "student") -> dict:
        try:
            return model_service.reject(model_id, kind)
        except ModelError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/models/{model_id}/promote")
    def promote_model(model_id: str, kind: str = "student") -> dict:
        try:
            return model_service.promote(model_id, kind)
        except ModelError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/models/{model_id}/rollback")
    def rollback_model(model_id: str, kind: str = "student") -> dict:
        try:
            return model_service.rollback(model_id, kind)
        except ModelError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/reviews/{run_id}/decision")
    def post_decision(run_id: str, body: ReviewDecision) -> dict:
        try:
            return review_service.submit_decision(run_id, body.model_dump())
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        except ReviewError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/datasets", status_code=201)
    def create_dataset(manifest: DatasetManifest) -> dict:
        path = store.write_manifest(manifest)
        index.upsert_dataset(
            manifest.dataset_id,
            manifest.version,
            manifest.project_id,
            manifest.purpose,
            store.sha256_file(path),
            str(path),
        )
        return {"dataset_id": manifest.dataset_id, "version": manifest.version, "manifest_path": str(path)}

    dist_dir = root / "web" / "frontend" / "dist"
    assets_dir = dist_dir / "assets"

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard() -> str:
        idx = dist_dir / "index.html"
        if idx.exists():
            return idx.read_text(encoding="utf-8")
        return _dashboard_html()

    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    runs_dir = root / "runs"
    if runs_dir.is_dir():
        app.mount("/runs", StaticFiles(directory=runs_dir), name="runs")

    return app


app = create_app()