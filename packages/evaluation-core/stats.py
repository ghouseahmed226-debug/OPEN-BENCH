"""Statistical confidence interval utilities for benchmark results."""
from __future__ import annotations

import math
import random


def wilson_confidence_interval(successes: int, total: int, z: float = 1.959964) -> dict[str, float] | None:
    """Compute Wilson score confidence interval (default 95%) for a binomial proportion."""
    if total <= 0:
        return None
    p = max(0.0, min(1.0, successes / total))
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return {
        "lower": round(max(0.0, center - margin), 6),
        "upper": round(min(1.0, center + margin), 6),
        "level": 0.95,
        "method": "wilson",
    }


def bootstrap_mean_ci(
    values: list[float],
    n_bootstrap: int = 500,
    seed: int = 42,
    alpha: float = 0.05,
) -> dict[str, float] | None:
    """Deterministic percentile bootstrap CI for a list of numeric scores."""
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    n = len(values)
    means: list[float] = []
    for _ in range(n_bootstrap):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lo_idx = max(0, int((alpha / 2.0) * len(means)))
    hi_idx = min(len(means) - 1, int((1.0 - alpha / 2.0) * len(means)))
    return {
        "lower": round(means[lo_idx], 6),
        "upper": round(means[hi_idx], 6),
        "level": round(1.0 - alpha, 4),
        "method": "bootstrap_percentile",
    }
