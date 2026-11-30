"""Unit tests on data with a known answer."""
import math

import numpy as np

from p2p import stats


def test_benford_constants_sum_to_one():
    assert abs(stats.BENFORD.sum() - 1) < 1e-12
    assert abs(stats.BENFORD[0] - math.log10(2)) < 1e-12  # digit 1 = 30.1%


def test_first_digits():
    assert stats.first_digits([123, 0.045, 9, 8000, -5, 0]).tolist() == [1, 4, 9, 8]


def test_benford_conforming_data_passes():
    rng = np.random.default_rng(1)
    x = 10 ** rng.uniform(0, 6, 200_000)       # log-uniform data is Benford by construction
    t = stats.benford_test(x)
    assert t["mad"] < 0.002 and t["mad_label"] == "close conformity"
    assert t["chi2_p"] > 0.001


def test_benford_uniform_digits_fail():
    rng = np.random.default_rng(1)
    digits = rng.integers(1, 10, 50_000)        # every first digit equally likely: not Benford
    t = stats.benford_test(digits * 100.0)
    assert t["mad_label"] == "nonconformity" and t["chi2_p"] < 1e-6


def test_clopper_pearson_rule_of_three():
    # 0 deviations in 59 items: upper 95% bound is just under 5% (the classic n=59 sample)
    assert abs(stats.clopper_pearson_upper(0, 59) - 0.0487) < 0.0005
    assert stats.zero_deviation_sample_size(0.05) == 59
    assert stats.zero_deviation_sample_size(0.02) == 149
    assert stats.clopper_pearson_upper(10, 10) == 1.0


def test_sampling_bound_covers_truth_at_least_95pct():
    sim = stats.simulate_audits(pop_size=100_000, pop_deviations=2_000, n=200, tolerable=0.05, reps=4000)
    assert sim["share_bound_covers_true_rate"] >= 0.94     # nominal 95% (exact method is conservative)
    assert abs(sim["mean_sample_rate"] - 0.02) < 0.002     # sampling is unbiased
