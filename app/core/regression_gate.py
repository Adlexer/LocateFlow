"""Teacher regression gate (PROJECT.md §1.25).

A teacher candidate must not regress vs the baseline on shared evaluation
sets (original smoke set / previous validation set / independent GT).
Detects catastrophic forgetting, class confusion, localization, schema,
latency, memory. This module implements the metric comparison core; the
platform records the gate result on the model before promotion.
"""
from __future__ import annotations

DEFAULT_TOLERANCES: dict[str, float] = {
    "f1": 0.05,
    "mAP50": 0.05,
    "mAP50_95": 0.05,
    "precision": 0.05,
    "recall": 0.05,
    "iou": 0.05,
}

# metrics where LOWER is better (latency ms, memory MB); tolerance is relative
LOWER_IS_BETTER: dict[str, float] = {"latency_ms": 0.10, "memory_mb": 0.10}


def teacher_regression_pass(
    candidate: dict,
    baseline: dict,
    tolerances: dict[str, float] | None = None,
) -> tuple[bool, dict]:
    """Compare candidate vs baseline on shared metric keys.

    Returns (passed, detail) where detail lists per-metric deltas.
    Higher-is-better: candidate >= baseline - tol (absolute).
    Lower-is-better:  candidate <= baseline * (1 + tol) (relative).
    """
    tol = {**DEFAULT_TOLERANCES, **(tolerances or {})}
    detail: dict[str, dict] = {}
    ok = True
    for key, base in baseline.items():
        cand = candidate.get(key)
        if cand is None:
            continue
        if key in LOWER_IS_BETTER:
            t = tol.get(key, LOWER_IS_BETTER[key])
            passed = cand <= base * (1 + t)
            delta = base - cand  # positive = improvement
        elif key in tol:
            t = tol[key]
            passed = cand >= base - t
            delta = cand - base
        else:
            continue
        detail[key] = {
            "baseline": base, "candidate": cand, "delta": round(delta, 4),
            "tolerance": t, "passed": passed,
        }
        ok = ok and passed
    return ok, detail