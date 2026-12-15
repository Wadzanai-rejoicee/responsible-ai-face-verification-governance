"""Bias mitigation by calibrating a decision threshold for each group.

Each group gets the threshold that gives it the same target false match rate,
instead of one shared threshold that is strict for some groups and loose for
others.

Governance trade-off: this method uses demographic group at decision time.
That can conflict with anti-discrimination rules or privacy commitments in
some settings, so it needs legal review and documented approval before use
(see the MANAGE section of docs/governance_framework.md). Alternatives that
avoid this, such as retraining on more balanced data, should be considered.
"""
import numpy as np


def calibrate_group_thresholds(trials, target_fmr):
    """Return group -> threshold so each group's FMR is close to target_fmr."""
    thresholds = {}
    for group, g in trials.groupby("group"):
        impostor = g.loc[~g["is_genuine"], "score"].to_numpy()
        # Just above the score that only `target_fmr` of impostor trials exceed,
        # so the group's FMR does not go over the target.
        cutoff = np.quantile(impostor, 1 - target_fmr, method="higher")
        thresholds[group] = float(np.nextafter(cutoff, np.inf))
    return thresholds
