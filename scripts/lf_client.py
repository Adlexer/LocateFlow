#!/usr/bin/env python3
"""LocateFlow Control Plane client (P6 agent adapter / CLI base).

All commands go through the API (http://127.0.0.1:8767); this client NEVER
touches the artifact store / run state directly (PROJECT.md §1.34, §10-E).
Zero third-party deps (stdlib urllib).
"""
import argparse
import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8767"


def api(method: str, path: str, payload: dict | None = None, timeout: int = 60):
    body = None
    headers = {}
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        print(f"[lf] API {method} {path} -> {exc.code}: {detail}", file=sys.stderr)
        raise SystemExit(1)


def pj(data, **kw):
    print(json.dumps(data, ensure_ascii=False, indent=2, **kw))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="lf", description="LocateFlow Control Plane client")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("project-list"); p.set_defaults(fn=lambda a: pj(api("GET", "/api/projects")))
    p = sub.add_parser("project-create"); p.add_argument("id"); p.add_argument("name"); p.add_argument("--classes", nargs="*", default=[]); p.set_defaults(fn=lambda a: pj(api("POST", "/api/projects", {"id": a.id, "name": a.name, "classes": a.classes})))

    p = sub.add_parser("run-create"); p.add_argument("project_id"); p.add_argument("--stages", nargs="+", required=True); p.add_argument("--config", default="{}"); p.set_defaults(fn=lambda a: pj(api("POST", "/api/runs", {"project_id": a.project_id, "stages": a.stages, "config": json.loads(a.config)})))
    p = sub.add_parser("run-start"); p.add_argument("run_id"); p.add_argument("--timeout", type=int, default=600); p.set_defaults(fn=lambda a: pj(api("POST", f"/api/runs/{a.run_id}/start", None, timeout=a.timeout)))
    p = sub.add_parser("run-status"); p.add_argument("run_id"); p.set_defaults(fn=lambda a: pj(api("GET", f"/api/runs/{a.run_id}")))
    p = sub.add_parser("run-list"); p.set_defaults(fn=lambda a: pj(api("GET", "/api/runs")))

    p = sub.add_parser("review-get"); p.add_argument("run_id"); p.set_defaults(fn=lambda a: pj(api("GET", f"/api/reviews/{a.run_id}")))
    p = sub.add_parser("review-decision"); p.add_argument("run_id"); p.add_argument("image"); p.add_argument("decision"); p.add_argument("--box-id", type=int); p.add_argument("--box", default=None); p.set_defaults(fn=lambda a: pj(api("POST", f"/api/reviews/{a.run_id}/decision", {"image": a.image, "box_id": a.box_id, "decision": a.decision, "box": json.loads(a.box) if a.box else None})))

    p = sub.add_parser("train-student"); p.add_argument("project_id"); p.add_argument("--data-yaml", required=True); p.add_argument("--epochs", type=int, default=200); p.add_argument("--batch", type=int, default=16); p.add_argument("--config", default="{}"); p.set_defaults(fn=lambda a: _train(a, "YOLO_TRAIN", {"data_yaml": a.data_yaml, "epochs": a.epochs, "batch": a.batch, **json.loads(a.config)}))
    p = sub.add_parser("train-teacher"); p.add_argument("project_id"); p.add_argument("--recipe", required=True); p.add_argument("--steps", type=int, default=150); p.add_argument("--config", default="{}"); p.set_defaults(fn=lambda a: _train(a, "TEACHER_TRAIN", {"recipe_path": a.recipe, "steps": a.steps, **json.loads(a.config)}))
    p = sub.add_parser("eval"); p.add_argument("project_id"); p.add_argument("--model", required=True); p.add_argument("--data-yaml", required=True); p.set_defaults(fn=lambda a: _train(a, "EVALUATE", {"model": a.model, "data_yaml": a.data_yaml}))

    p = sub.add_parser("model-list"); p.add_argument("--kind", default=None); p.set_defaults(fn=lambda a: pj(api("GET", f"/api/models?kind={a.kind}" if a.kind else "/api/models")))
    p = sub.add_parser("model-promote"); p.add_argument("id"); p.add_argument("--kind", default="student"); p.set_defaults(fn=lambda a: pj(api("POST", f"/api/models/{a.id}/promote?kind={a.kind}")))
    p = sub.add_parser("model-reject"); p.add_argument("id"); p.add_argument("--kind", default="student"); p.set_defaults(fn=lambda a: pj(api("POST", f"/api/models/{a.id}/reject?kind={a.kind}")))

    p = sub.add_parser("convergence"); p.set_defaults(fn=lambda a: pj(api("GET", "/api/convergence")))
    p = sub.add_parser("report-generate"); p.set_defaults(fn=lambda a: pj(api("POST", "/api/reports/generate")))

    a = ap.parse_args()
    a.fn(a)


def _train(a, stage: str, config: dict):
    run = api("POST", "/api/runs", {"project_id": a.project_id, "stages": [stage], "config": config})
    print(f"[lf] run {run['id']} created; starting...", file=sys.stderr)
    pj(api("POST", f"/api/runs/{run['id']}/start", None, timeout=a.timeout))


if __name__ == "__main__":
    main()