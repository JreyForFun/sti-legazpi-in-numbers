"""Statistical helpers shared by the analysis scripts: Wilson intervals for proportions and
percentile bootstrap intervals for other statistics."""

import math

import numpy as np

BOOTSTRAP_DRAWS = 5000


def wilson(successes, n, z=1.959964):
    """Wilson score interval (95% by default) for a proportion; returns (low, high)."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def bootstrap_ci(values, rng, statistic=np.median, draws=BOOTSTRAP_DRAWS, level=0.95):
    """Percentile bootstrap interval for a statistic of one sample; returns (low, high).

    rng is a numpy Generator, so results are reproducible from the caller's seed.
    """
    values = np.asarray(values, dtype=float)
    samples = rng.choice(values, size=(draws, len(values)), replace=True)
    estimates = statistic(samples, axis=1)
    tail = (1 - level) / 2 * 100
    low, high = np.percentile(estimates, [tail, 100 - tail])
    return float(low), float(high)
