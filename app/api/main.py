"""Control Plane API skeleton (PROJECT.md §1.32) — Phase P0.

UI / CLI / Agent are all clients of this API and must not bypass it to
touch run state or artifacts directly (§1.2 Layer 3, design principle #8/#9).
"""
from __future__ import annotations

import json
import re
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
from app.storage.manifest import AnnotationEntry, ClassDef, DatasetManifest, ImageEntry, ParentRef
from app.storage.sqlite_index import SqliteIndex

SERVICE_VERSION = "1.0.0"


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


class PromoteGt(BaseModel):
    dataset_id: str
    version: str = "v1"
    purpose: str = "gt_training"
    parent: dict | None = None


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

    def _guard_run_id(run_id: str) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_\-]+", run_id):
            raise HTTPException(status_code=400, detail=f"invalid run_id: {run_id}")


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
        rows = index.list_datasets()
        for r in rows:
            try:
                r["data_root"] = store.read_manifest(r["dataset_id"], r["version"]).data_root
            except Exception:
                r["data_root"] = None
        return rows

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
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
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

    @app.get("/api/settings")
    def get_settings() -> dict:
        import platform as _platform
        import sys as _sys
        return {
            "service": "locateflow",
            "version": SERVICE_VERSION,
            "python": _sys.executable,
            "python_version": _platform.python_version(),
            "os": _platform.platform(),
            "workspace": str(root),
            "runtime_backend": runtime.backend,
            "wsl_available": bool(getattr(runtime, "wsl_available", False)),
            "wsl_distro": runtime.cfg.wsl_distro,
            "runtime_mode": runtime.cfg.mode,
            "reports_dir": str(root / "reports"),
            "runs_dir": str(root / "runs"),
            "models_dir": str(root / "models"),
            "api_docs": "/docs",
        }

    @app.get("/api/projects/{project_id}")
    def get_project(project_id: str) -> dict:
        proj = index.get_project(project_id)
        if proj is None:
            raise HTTPException(status_code=404, detail="project not found")
        proj["datasets"] = [d for d in index.list_datasets() if d.get("project_id") == project_id]
        proj["runs"] = [r for r in run_service.list_runs() if r.get("project_id") == project_id]
        return proj

    @app.get("/api/datasets/{dataset_id}")
    def get_dataset(dataset_id: str) -> dict:
        versions = [d for d in index.list_datasets() if d.get("dataset_id") == dataset_id]
        if not versions:
            raise HTTPException(status_code=404, detail="dataset not found")
        return {"dataset_id": dataset_id, "versions": versions, "latest": versions[-1]}

    @app.get("/api/runs/{run_id}/logs")
    def get_run_logs(run_id: str) -> dict:
        _guard_run_id(run_id)
        base = store.run_dir(run_id) / "logs"
        if not base.is_dir():
            raise HTTPException(status_code=404, detail="run logs not found")
        files = []
        for pth in sorted(base.rglob("*")):
            if pth.is_file():
                size = pth.stat().st_size
                tail = pth.read_text(encoding="utf-8", errors="replace")[-6000:] if size else ""
                files.append({"path": pth.relative_to(base).as_posix(), "size": size, "tail": tail})
        return {"run_id": run_id, "logs_dir": str(base), "files": files}

    @app.get("/api/runs/{run_id}/artifacts")
    def get_run_artifacts(run_id: str) -> dict:
        _guard_run_id(run_id)
        base = store.run_dir(run_id) / "artifacts"
        if not base.is_dir():
            raise HTTPException(status_code=404, detail="run artifacts not found")
        tree = []
        for pth in sorted(base.rglob("*")):
            rel = pth.relative_to(base).as_posix()
            tree.append({"path": rel, "type": "dir" if pth.is_dir() else "file", "size": None if pth.is_dir() else pth.stat().st_size})
        return {"run_id": run_id, "artifacts_dir": str(base), "tree": tree}

    @app.get("/api/runs/{run_id}/metrics")
    def get_run_metrics(run_id: str) -> dict:
        _guard_run_id(run_id)
        base = store.run_dir(run_id) / "metrics"
        files = []
        if base.is_dir():
            for pth in sorted(base.glob("*.json")):
                try:
                    content = json.loads(pth.read_text(encoding="utf-8"))
                except Exception:
                    content = None
                files.append({"name": pth.name, "content": content})
        return {"run_id": run_id, "files": files}

    @app.post("/api/runs/{run_id}/cancel")
    def cancel_run(run_id: str) -> dict:
        try:
            return run_service.transition(run_id, "CANCELLED", note="cancelled from UI")
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        except TransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/runs/{run_id}/retry")
    def retry_run(run_id: str) -> dict:
        try:
            return run_service.transition(run_id, "QUEUED", note="retry from UI")
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        except TransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/runs/{run_id}/rollback")
    def rollback_run(run_id: str) -> dict:
        try:
            return run_service.transition(run_id, "ROLLED_BACK", note="rollback from UI")
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        except TransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/runs/{run_id}/pause")
    def pause_run(run_id: str) -> dict:
        try:
            cur = run_service.get(run_id)
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        if cur["state"] in ("WAITING_REVIEW", "REVIEWING"):
            return {"run": cur, "note": "run is already paused at the review gate"}
        raise HTTPException(
            status_code=409,
            detail=(
                f"cannot pause from state {cur['state']}: the synchronous scheduler "
                "has no mid-stage interruption; the review gate is the natural pause "
                "point, otherwise cancel the run"
            ),
        )

    @app.post("/api/runs/{run_id}/resume")
    def resume_run(run_id: str) -> dict:
        try:
            return run_service.start(run_id)
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail="run not found") from exc
        except TransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except GpuBusyError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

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

    @app.get("/api/reports")
    def get_reports() -> dict:
        base = root / "reports" / "platform"
        out = {}
        for name in ("progress_report", "result_report", "INDEX"):
            p = base / f"{name}.md"
            out[name] = p.read_text(encoding="utf-8") if p.exists() else None
        return out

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

    @app.post("/api/runs/{run_id}/promote-gt")
    def promote_gt(run_id: str, body: PromoteGt) -> dict:
        """反哺：把 run 内 BUILD_GT 产出的真值标注注册为新数据集版本（Q2/Q3 闭环）。"""
        _guard_run_id(run_id)
        run_dir = store.run_dir(run_id)
        if not (run_dir / "run.json").exists():
            raise HTTPException(status_code=404, detail="run not found")
        gt_dir = run_dir / "artifacts" / "gt"
        if not gt_dir.is_dir():
            raise HTTPException(
                status_code=409, detail="run 尚无 GT 产物（需先执行 BUILD_GT 阶段）"
            )
        meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))

        classes = ["electric scooter", "bicycle"]
        classes_txt = gt_dir / "classes.txt"
        if classes_txt.exists():
            classes = [
                ln.strip()
                for ln in classes_txt.read_text(encoding="utf-8").splitlines()
                if ln.strip()
            ]

        # parent: explicit, else derive from run.dataset_version matching a registered dataset
        parent = body.parent
        if not parent:
            dv = meta.get("dataset_version")
            if dv:
                for d in index.list_datasets():
                    if f"{d['dataset_id']}_{d['version']}" == dv:
                        parent = {"dataset_id": d["dataset_id"], "version": d["version"]}
                        break

        def _img_size(img_path: Path) -> tuple[int, int]:
            try:
                from PIL import Image as _PIL
                with _PIL.open(img_path) as im:
                    return im.width, im.height
            except Exception:
                return 0, 0

        images = []
        total_boxes = 0
        for img in sorted(gt_dir.iterdir()):
            if img.suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
                continue
            txt = img.with_suffix(".txt")
            anns = []
            if txt.exists():
                for line in txt.read_text(encoding="utf-8").splitlines():
                    parts = line.split()
                    if len(parts) < 5:
                        continue
                    cid = int(float(parts[0]))
                    cx, cy, w, h = (float(v) for v in parts[1:5])
                    anns.append(
                        AnnotationEntry(
                            id=f"{img.name}:{cid}",
                            source="human",
                            class_id=cid,
                            bbox=[cx, cy, w, h],
                        )
                    )
            w, h = _img_size(img)
            images.append(
                ImageEntry(
                    id=f"{run_id}:{img.name}",
                    path=str(img),
                    width=w,
                    height=h,
                    annotations=anns,
                )
            )
            total_boxes += len(anns)

        manifest = DatasetManifest(
            dataset_id=body.dataset_id,
            version=body.version,
            project_id=meta.get("project_id", "unknown"),
            parent=ParentRef(**parent) if parent else None,
            purpose=body.purpose,
            classes=[ClassDef(id=i, name=name) for i, name in enumerate(classes)],
            data_root=str(gt_dir),
            images=images,
        )
        path = store.write_manifest(manifest)
        index.upsert_dataset(
            manifest.dataset_id,
            manifest.version,
            manifest.project_id,
            manifest.purpose,
            store.sha256_file(path),
            str(path),
        )
        return {
            "dataset_id": manifest.dataset_id,
            "version": manifest.version,
            "manifest_path": str(path),
            "images": len(images),
            "boxes": total_boxes,
            "parent": manifest.parent.model_dump() if manifest.parent else None,
        }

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
