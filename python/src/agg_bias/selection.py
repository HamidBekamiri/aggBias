"""Sector-count selection from raw frontier results, matching the R selector."""
import numpy as np


def _frontier_rows(frontier):
    rows = list(frontier)
    if not rows:
        raise ValueError("frontier cannot be empty")
    try:
        ks = np.asarray([row["k"] for row in rows], dtype=float)
        bias = np.asarray([row["rms_bias"] for row in rows], dtype=float)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("frontier rows require numeric k and rms_bias") from exc
    if (ks.ndim != 1 or bias.ndim != 1 or not np.all(np.isfinite(ks))
            or not np.all(np.isfinite(bias)) or np.any(ks < 1)
            or np.any(ks != np.floor(ks)) or len(set(ks)) != len(ks) or np.any(bias < 0)):
        raise ValueError("frontier requires unique positive integer k and finite nonnegative rms_bias")
    return sorted(rows, key=lambda row: row["k"])


def select_aggregation_level(frontier, method="elbow", *, max_bias=None, min_strength=0.05):
    """Select an elbow or smallest tested K meeting max_bias.

    Elbow: maximum interior gap below the endpoint chord after normalizing
    actual K spacing and endpoint bias reduction. The gap must strictly exceed
    min_strength (default 5% of the endpoint reduction). Ties choose the lowest
    K. Flat/increasing endpoints, fewer than three points, or a weak bend return
    k=None and fit=None. Threshold selection also returns None if unmet.
    Uses raw bias, never best_so_far. This heuristic depends on the K range,
    shock moments and local search effort; use equal settings at every K.
    """
    if method not in ("elbow", "threshold"):
        raise ValueError("method must be 'elbow' or 'threshold'")
    if not np.isscalar(min_strength) or not np.isfinite(min_strength) or not 0 <= min_strength <= 1:
        raise ValueError("min_strength must be between 0 and 1")
    rows = _frontier_rows(frontier)
    ks = np.array([r["k"] for r in rows], dtype=float)
    bias = np.array([r["rms_bias"] for r in rows], dtype=float)
    scores = np.full(len(rows), np.nan)
    index = None
    reason = "No clear elbow in the supplied K range"
    if method == "threshold":
        if max_bias is None or not np.isscalar(max_bias) or not np.isfinite(max_bias) or max_bias < 0:
            raise ValueError("threshold selection requires a finite nonnegative max_bias")
        eligible = np.flatnonzero(bias <= max_bias)
        if eligible.size:
            index = int(eligible[0])
        reason = "No tested K meets max_bias" if index is None else "Smallest tested K meeting max_bias"
    elif len(rows) < 3:
        reason = "Elbow selection requires at least three tested K values"
    elif bias[0] - bias[-1] > 1e-12 * bias.max():
        scores = 1 - (ks - ks[0]) / (ks[-1] - ks[0]) - (bias - bias[-1]) / (bias[0] - bias[-1])
        candidate = int(np.argmax(scores[1:-1])) + 1
        if scores[candidate] > max(min_strength, 1e-12):
            index = candidate
            reason = "Largest normalized gap below the endpoint chord"
    table = [dict(row, elbow_score=float(score)) for row, score in zip(rows, scores)]
    return dict(k=None if index is None else int(ks[index]), method=method, reason=reason,
                strength=None if index is None or method != "elbow" else float(scores[index]),
                max_bias=float(max_bias) if method == "threshold" else None,
                nonmonotone=bool(np.any(np.diff(bias) > 1e-12 * bias.max())),
                table=table, fit=None if index is None else rows[index].get("fit"))
