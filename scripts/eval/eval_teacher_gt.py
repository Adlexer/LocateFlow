#!/usr/bin/env python3
"""Teacher predictions vs human GT (P4 regression gate input, §1.25).

Both sides are YOLO-txt dirs (walked recursively, matched by file stem).
Matching: greedy one-to-one IoU>=0.5 + same class -> TP; else FP/FN.
Pure python (platform env).
"""
import argparse
import json
from pathlib import Path

CLASSES = ["electric scooter", "bicycle"]
IOU_THR = 0.5


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def parse_txt(path: Path):
    """Return list of (class_id, xyxy)."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 5:
            continue
        cid = int(parts[0])
        cx, cy, w, h = (float(x) for x in parts[1:5])
        out.append((cid, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]))
    return out


def scan(dir_path: Path) -> dict[str, list]:
    files = {}
    for p in sorted(Path(dir_path).rglob("*.txt")):
        if p.name == "classes.txt":
            continue
        files[p.stem] = parse_txt(p)
    return files


def match(gts, preds):
    used = [False] * len(preds)
    tp = fp = fn = 0
    for g_cls, g_box in gts:
        best, bi = -1.0, -1
        for j, (p_cls, p_box) in enumerate(preds):
            if used[j] or p_cls != g_cls:
                continue
            v = iou(g_box, p_box)
            if v > best:
                best, bi = v, j
        if best >= IOU_THR:
            used[bi] = True
            tp += 1
        else:
            fn += 1
    fp = sum(1 for u in used if not u)
    return tp, fp, fn


def main():
    ap = argparse.ArgumentParser(description="teacher preds vs GT")
    ap.add_argument("--pred", required=True)
    ap.add_argument("--gt", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    preds = scan(Path(args.pred))
    gts = scan(Path(args.gt))
    common = sorted(set(preds) & set(gts))
    tp = fp = fn = 0
    per_class = {}
    for stem in common:
        t, f, n = match(gts[stem], preds[stem])
        tp += t; fp += f; fn += n
        for cid, _ in gts[stem]:
            per_class.setdefault(cid, [0, 0, 0])
        # count class-wise: simpler aggregate by matching per class separately
    # class-wise
    cls_stat = {}
    for cid in range(len(CLASSES)):
        ct = cf = cn = 0
        for stem in common:
            g = [(c, b) for c, b in gts[stem] if c == cid]
            p = [(c, b) for c, b in preds[stem] if c == cid]
            t, f, n = match(g, p)
            ct += t; cf += f; cn += n
        cls_stat[CLASSES[cid]] = {"tp": ct, "fp": cf, "fn": cn}
    p_ = tp / (tp + fp) if tp + fp else 0.0
    r_ = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p_ * r_ / (p_ + r_) if p_ + r_ else 0.0
    result = {
        "iou_thr": IOU_THR,
        "images": len(common),
        "gt_boxes": tp + fn,
        "pred_boxes": tp + fp,
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(p_, 4),
        "recall": round(r_, 4),
        "f1": round(f1, 4),
        "per_class": cls_stat,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[eval-teacher-gt] images={result['images']} gt={result['gt_boxes']} "
          f"P={result['precision']} R={result['recall']} F1={result['f1']}")


if __name__ == "__main__":
    main()