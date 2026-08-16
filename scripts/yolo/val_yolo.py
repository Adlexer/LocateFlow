#!/usr/bin/env python3
"""YOLO val entry (P3 EvaluateStage): mAP50/mAP50-95/precision/recall -> JSON."""
import argparse
import json
from pathlib import Path

from ultralytics import YOLO


def main():
    ap = argparse.ArgumentParser(description="YOLO val (metrics to JSON)")
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", required=True, help="data.yaml path")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--conf", type=float, default=0.001)
    ap.add_argument("--device", default="0")
    ap.add_argument("--out", required=True, help="metrics JSON output path")
    args = ap.parse_args()

    model = YOLO(args.model)
    m = model.val(data=args.data, imgsz=args.imgsz, conf=args.conf, device=args.device)
    metrics = {
        "mAP50": round(float(m.box.map50), 4),
        "mAP50_95": round(float(m.box.map), 4),
        "precision": round(float(m.box.mp), 4),
        "recall": round(float(m.box.mr), 4),
        "model": args.model,
        "data": args.data,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[yolo-val] {metrics}")


if __name__ == "__main__":
    main()