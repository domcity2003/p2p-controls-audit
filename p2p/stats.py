"""Statistics used by the audit: Benford's law and attribute sampling.

Everything here is plain numpy/scipy so it can be unit-tested on data with a known answer.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

BENFORD = np.array([math.log10(1 + 1 / d) for d in range(1, 10)])

# Nigrini's mean-absolute-deviation conformity bands for the FIRST digit test.
MAD_BANDS = [(0.006, "close conformity"), (0.012, "acceptable conformity"),
             (0.015, "marginally acceptable conformity")]


def first_digits(values) -> np.ndarray:
    v = np.asarray(values, dtype=float)
    v = v[v > 0]
    exp = np.floor(np.log10(v))
    return (v // 10 ** exp).astype(int)


def mad_label(mad: float) -> str:
    for bound, label in MAD_BANDS:
        if mad <= bound:
            return label
    return "nonconformity"


def benford_test(values) -> dict:
    """First-digit Benford test. Returns counts, chi-square (df=8), p-value and MAD."""
    d = first_digits(values)
    n = len(d)
    obs = np.bincount(d, minlength=10)[1:10]
    exp = BENFORD * n
    chi2 = float(((obs - exp) ** 2 / exp).sum())
    p = float(stats.chi2.sf(chi2, df=8))
    props = obs / n
    mad = float(np.abs(props - BENFORD).mean())
    # per-digit z-statistic (Nigrini), with continuity correction
    se = np.sqrt(BENFORD * (1 - BENFORD) / n)
    z = (np.abs(props - BENFORD) - 1 / (2 * n)) / se
    return {
        "n": int(n),
        "observed_counts": obs.tolist(),
        "observed_share": props.round(5).tolist(),
        "expected_share": BENFORD.round(5).tolist(),
        "chi2": chi2,
        "chi2_p": p,
        "chi2_crit_5pct": float(stats.chi2.ppf(0.95, 8)),
        "mad": mad,
        "mad_label": mad_label(mad),
        "z_by_digit": z.round(2).tolist(),
    }


def clopper_pearson_upper(k: int, n: int, conf: float = 0.95) -> float:
    """One-sided upper confidence bound for a proportion (exact binomial)."""
    if k >= n:
        return 1.0
    return float(stats.beta.ppf(conf, k + 1, n - k))


def zero_deviation_sample_size(tolerable_rate: float, conf: float = 0.95) -> int:
    """Smallest n such that seeing 0 deviations proves rate <= tolerable at `conf`."""
    return math.ceil(math.log(1 - conf) / math.log(1 - tolerable_rate))


def simulate_audits(pop_size: int, pop_deviations: int, n: int, tolerable: float,
                    reps: int = 10000, conf: float = 0.95, seed: int = 2019) -> dict:
    """Draw `reps` simple random samples (without replacement) of size n from a population
    whose true deviation count is known (the 100% census) and see what the auditor concludes."""
    rng = np.random.default_rng(seed)
    k = rng.hypergeometric(pop_deviations, pop_size - pop_deviations, n, size=reps)
    ub = np.array([clopper_pearson_upper(int(x), n, conf) for x in np.unique(k)])
    ub_map = dict(zip(np.unique(k).tolist(), ub))
    upper = np.array([ub_map[int(x)] for x in k])
    true_rate = pop_deviations / pop_size
    return {
        "n": n,
        "true_rate": true_rate,
        "mean_sample_rate": float((k / n).mean()),
        "mean_upper_bound": float(upper.mean()),
        "share_bound_covers_true_rate": float((upper >= true_rate).mean()),
        "share_zero_deviations": float((k == 0).mean()),
        "share_conclude_within_tolerable": float((upper <= tolerable).mean()),
        "truth_within_tolerable": bool(true_rate <= tolerable),
    }
