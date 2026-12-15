"""Simulated face verification results for the governance audit.

A face verification system compares two face images and returns a similarity
score. A pair of images of the same person is a "genuine" trial; a pair of two
different people is an "impostor" trial. The system declares a match when the
score is at or above a threshold.

The data here is SIMULATED. The group-level differences are modeled on patterns
reported in published audits (Buolamwini and Gebru, "Gender Shades", 2018;
NIST FRVT Part 3: Demographic Effects, NISTIR 8280, 2019), where some
demographic groups saw higher error rates. To audit a real system, replace
`simulate_verification_trials` with a loader that returns the same columns:
`group`, `is_genuine` and `score`.
"""
import numpy as np
import pandas as pd

# (genuine mean, impostor mean) of the similarity score for each group.
# A higher impostor mean means more false matches at a shared threshold;
# a lower genuine mean means more false non-matches.
GROUP_PROFILES = {
    "darker_female": (0.74, 0.40),
    "darker_male": (0.77, 0.36),
    "lighter_female": (0.78, 0.33),
    "lighter_male": (0.80, 0.30),
}
SCORE_SPREAD = 0.08


def simulate_verification_trials(n_per_group=5000, seed=42):
    """Return one row per trial with columns group, is_genuine and score."""
    rng = np.random.default_rng(seed)
    frames = []
    for group, (genuine_mean, impostor_mean) in GROUP_PROFILES.items():
        half = n_per_group // 2
        genuine = rng.normal(genuine_mean, SCORE_SPREAD, half)
        impostor = rng.normal(impostor_mean, SCORE_SPREAD, n_per_group - half)
        frames.append(pd.DataFrame({
            "group": group,
            "is_genuine": [True] * half + [False] * (n_per_group - half),
            "score": np.clip(np.concatenate([genuine, impostor]), 0, 1),
        }))
    return pd.concat(frames, ignore_index=True)
