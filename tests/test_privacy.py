import numpy as np
import pandas as pd
import pytest

from rai_governance.privacy import privatize_counts


def counts():
    return pd.DataFrame({
        "threshold": [0.5, 0.5],
        "genuine_total": [1000, 1000],
        "false_non_matches": [50, 10],
        "impostor_total": [1000, 1000],
        "false_matches": [5, 1],
    }, index=["a", "b"])


def test_noisy_counts_stay_valid():
    noisy = privatize_counts(counts(), epsilon=0.1, rng=np.random.default_rng(0))
    assert (noisy["false_matches"] <= noisy["impostor_total"]).all()
    assert (noisy["false_non_matches"] <= noisy["genuine_total"]).all()
    assert (noisy[["false_matches", "false_non_matches"]] >= 0).all().all()


def test_more_privacy_means_more_noise():
    rng = np.random.default_rng(1)
    def avg_error(eps):
        return np.mean([abs(privatize_counts(counts(), eps, rng)["genuine_total"] - 1000).mean() for _ in range(300)])
    assert avg_error(0.1) > avg_error(10)


def test_rejects_invalid_epsilon():
    with pytest.raises(ValueError):
        privatize_counts(counts(), epsilon=0)
