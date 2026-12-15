import pandas as pd

from rai_governance.fairness import FairnessPolicy, check_policy, disparity_ratio, error_counts, error_rates
from rai_governance.mitigation import calibrate_group_thresholds
from rai_governance.data import simulate_verification_trials


def small_trials():
    return pd.DataFrame({
        "group": ["a"] * 4 + ["b"] * 4,
        "is_genuine": [True, True, False, False] * 2,
        "score": [0.9, 0.4, 0.7, 0.2, 0.8, 0.9, 0.1, 0.2],
    })


def test_error_counts_shared_threshold():
    counts = error_counts(small_trials(), 0.5)
    assert counts.loc["a", "false_non_matches"] == 1   # 0.4 rejected
    assert counts.loc["a", "false_matches"] == 1       # 0.7 accepted
    assert counts.loc["b", "false_non_matches"] == 0
    assert counts.loc["b", "false_matches"] == 0


def test_error_rates_values():
    rates = error_rates(error_counts(small_trials(), 0.5))
    assert rates.loc["a", "FMR"] == 0.5
    assert rates.loc["a", "FNMR"] == 0.5


def test_disparity_ratio():
    assert disparity_ratio([0.01, 0.02]) == 2.0
    assert disparity_ratio([0.03, 0.03]) == 1.0


def test_policy_flags_failures():
    rates = error_rates(error_counts(small_trials(), 0.5))
    findings = check_policy(rates, FairnessPolicy(max_fmr=0.1, max_fnmr=0.1))
    assert any(status == "FAIL" for status, _ in findings)


def test_group_thresholds_meet_target_fmr():
    trials = simulate_verification_trials(n_per_group=4000, seed=1)
    target = 0.01
    rates = error_rates(error_counts(trials, calibrate_group_thresholds(trials, target)))
    assert (rates["FMR"] <= target).all()
