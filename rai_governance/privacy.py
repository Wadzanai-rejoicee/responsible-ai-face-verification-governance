"""Differential privacy for publishing the audit's group statistics.

An audit report that publishes exact counts per demographic group can leak
information about individuals, especially in small groups. The Laplace
mechanism adds calibrated random noise so the published numbers barely change
whether or not any single trial is included.

Privacy unit: one verification trial. A trial falls in exactly one group, adds
1 to its group's total, and adds at most 1 to that group's error count. So
adding or removing one trial changes the full released table by at most 2
(L1 sensitivity = 2), and groups are disjoint (parallel composition). Noise is
therefore drawn with scale 2 / epsilon on every count.

If one person can appear in many trials, the sensitivity grows with the
maximum number of trials per person, and the scale must grow with it.
"""
import numpy as np

COUNT_COLUMNS = ["genuine_total", "false_non_matches", "impostor_total", "false_matches"]
SENSITIVITY = 2.0


def privatize_counts(counts, epsilon, rng=None):
    """Return a copy of the counts table with Laplace noise added.

    Smaller epsilon means stronger privacy and noisier numbers.
    Results are rounded and clipped to valid ranges (post-processing,
    which does not weaken the privacy guarantee).
    """
    if epsilon <= 0:
        raise ValueError("epsilon must be positive")
    rng = rng or np.random.default_rng()
    noisy = counts.copy()
    scale = SENSITIVITY / epsilon
    for col in COUNT_COLUMNS:
        noisy[col] = counts[col] + rng.laplace(0.0, scale, len(counts))
    noisy[COUNT_COLUMNS] = noisy[COUNT_COLUMNS].round().clip(lower=0)
    noisy["genuine_total"] = noisy["genuine_total"].clip(lower=1)
    noisy["impostor_total"] = noisy["impostor_total"].clip(lower=1)
    noisy["false_non_matches"] = noisy[["false_non_matches", "genuine_total"]].min(axis=1)
    noisy["false_matches"] = noisy[["false_matches", "impostor_total"]].min(axis=1)
    return noisy


def epsilon_tradeoff(counts, epsilons, metric_fn, repeats=200, seed=0):
    """Average absolute error of a metric at each epsilon.

    `metric_fn(counts)` returns a Series of per-group values, for example FMR.
    """
    rng = np.random.default_rng(seed)
    true_values = metric_fn(counts)
    results = []
    for eps in epsilons:
        errors = [
            (metric_fn(privatize_counts(counts, eps, rng)) - true_values).abs().mean()
            for _ in range(repeats)
        ]
        results.append((eps, float(np.mean(errors))))
    return results
