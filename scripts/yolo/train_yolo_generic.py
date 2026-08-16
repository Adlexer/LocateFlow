#!/usr/bin/env python3
"""Generic YOLO fine-tune entry (P3, PROJECT.md §1.19 recipe-driven).

Wraps ultralytics with recipe params; mirrors research train_yolo.sh logic but
parameterized. Run in the WSL `yolo` env (or any env with ultralytics).
"""
import argparse
import json
import sys
from pathlib import Path

from ultralytics import YOLO


def main():
    ap = argparse.ArgumentParser(description="YOLO fine-tune (recipe-driven)")
    ap.add_argument("--data", required=True, help="data.yaml path")
    ap.add_argument("--project", required=True, help="output project dir")
    ap.add_argument("--name", required=True, help="run name")
    ap.add_argument("--weights", default="yolo26s.pt")
    ap.add_argument("--epochs", type=int, default=200)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr0", type=float, default=0.01)
    ap.add_argument("--freeze", type=int, default=0)
    ap.add_argument("--patience", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", default="0")
    ap.add_argument("--cache", default=True)
    args = ap.parse_args()

    print(f"[yolo-train] data={args.data} epochs={args.epochs} batch={args.batch} "
          f"lr0={args.lr0} freeze={args.freeze} project={args.project} name={args.name}")
    model = YOLO(args.weights)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        lr0=args.lr0,
        freeze=args.freeze,
        patience=args.patience,
        seed=args.seed,
        workers=args.workers,
        device=args.device,
        cache=args.cache,
        project=args.project,
        name=args.name,
        exist_ok=True,
    )
    best = Path(args.project) / args.name / "weights" / "best.pt"
    print(f"[yolo-train] done -> {best}")


if __name__ == "__main__":
    main()