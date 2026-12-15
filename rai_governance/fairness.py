"""Bias audit: error rates per demographic group and checks against policy.

FMR  (false match rate):     share of impostor trials wrongly accepted.
FNMR (false non-match rate): share of genuine trials wrongly rejected.

In face recognition a false match can mean the wrong person is identified,
so FMR is usually the error that carries the most risk.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd


def error_counts(trials, thresholds):
    """Count trials and errors per group.

    `thresholds` is one number for a shared threshold, or a dict of
    group -> threshold when each group has its own.
    """
    rows = []
    for group, g in trials.groupby("group"):
        t = thresholds[group] if isinstance(thresholds, dict) else thresholds
        genuine = g.loc[g["is_genuine"], "score"]
        impostor = g.loc[~g["is_genuine"], "score"]
        rows.append({
            "group": group,
            "threshold": t,
            "genuine_total": len(genuine),
            "false_non_matches": int((genuine < t).sum()),
            "impostor_total": len(impostor),
            "false_matches": int((impostor >= t).sum()),
        })
    return pd.DataFrame(rows).set_index("group")


def error_rates(counts):
    """Turn error counts into FMR and FNMR per group."""
    rates = pd.DataFrame(index=counts.index)
    rates["threshold"] = counts["threshold"]
    rates["FMR"] = counts["false_matches"] / counts["impostor_total"]
    rates["FNMR"] = counts["false_non_matches"] / counts["genuine_total"]
    return rates


def disparity_ratio(values, floor=1e-6):
    """Highest group rate divided by the lowest. 1.0 means equal treatment."""
    values = np.asarray(values, dtype=float)
    return float(values.max() / max(values.min(), floor))


@dataclass
class FairnessPolicy:
    """Limits set by the governance board (see docs/governance_framework.md)."""
    max_fmr: float = 0.001          # at most 1 false match in 1,000 impostor trials
    max_fnmr: float = 0.05          # at most 5% of genuine users rejected
    max_disparity_ratio: float = 2.0  # worst group no more than 2x the best


def check_policy(rates, policy):
    """Return a list of (status, message) findings."""
    findings = []
    for metric, limit in (("FMR", policy.max_fmr), ("FNMR", policy.max_fnmr)):
        for group, value in rates[metric].items():
            if value > limit:
                findings.append(("FAIL", f"{group}: {metric} {value:.4%} is above the limit of {limit:.4%}"))
        ratio = disparity_ratio(rates[metric])
        status = "FAIL" if ratio > policy.max_disparity_ratio else "PASS"
        findings.append((status, f"{metric} disparity ratio {ratio:.2f} (limit {policy.max_disparity_ratio:.2f})"))
    return findings
