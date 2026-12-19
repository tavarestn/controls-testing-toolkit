"""Statistical attribute sampling for control testing.

Sample sizes follow the binomial model used in audit attribute sampling: the smallest n for which,
if the true deviation rate were equal to the tolerable rate, the chance of seeing no more than the
expected number of deviations would be at most (1 - confidence). Results are then evaluated with a
one-sided Clopper-Pearson upper bound.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import beta, binom


def sample_size(confidence: float = 0.95, tolerable_rate: float = 0.05, expected_deviations: int = 0,
                max_n: int = 5_000) -> int:
    """Smallest n with P(X <= expected_deviations | n, tolerable_rate) <= 1 - confidence."""
    if not 0 < tolerable_rate < 1 or not 0 < confidence < 1:
        raise ValueError("confidence and tolerable_rate must be between 0 and 1")
    for n in range(expected_deviations + 1, max_n + 1):
        if binom.cdf(expected_deviations, n, tolerable_rate) <= 1 - confidence:
            return n
    raise ValueError("no sample size found below max_n")


def upper_deviation_limit(deviations: int, n: int, confidence: float = 0.95) -> float:
    """One-sided Clopper-Pearson upper bound on the population deviation rate."""
    if deviations >= n:
        return 1.0
    return float(beta.ppf(confidence, deviations + 1, n - deviations))


def population_fingerprint(df: pd.DataFrame) -> str:
    """SHA-256 of the population, so the reviewer can prove which data the sample came from."""
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()


@dataclass
class SamplePlan:
    confidence: float
    tolerable_rate: float
    expected_deviations: int
    seed: int
    strata: str | None = None

    @property
    def size(self) -> int:
        return sample_size(self.confidence, self.tolerable_rate, self.expected_deviations)


def draw(population: pd.DataFrame, plan: SamplePlan) -> pd.DataFrame:
    """Simple random sample, or proportional stratified sample with at least one item per stratum.

    The seed is part of the plan, so the same sample can be redrawn by any reviewer.
    """
    n = min(plan.size, len(population))
    rng = np.random.default_rng(plan.seed)
    if not plan.strata:
        idx = rng.choice(len(population), size=n, replace=False)
        return population.iloc[np.sort(idx)].assign(stratum="all")

    groups = population.groupby(plan.strata, sort=True)
    sizes = groups.size()
    alloc = np.maximum(1, np.floor(sizes / sizes.sum() * n)).astype(int)
    while alloc.sum() < n:  # hand out the remainder to the largest strata
        alloc[(sizes - alloc).idxmax()] += 1
    picks = []
    for key, g in groups:
        k = min(int(alloc[key]), len(g))
        picks.append(g.iloc[np.sort(rng.choice(len(g), size=k, replace=False))].assign(stratum=key))
    return pd.concat(picks)


def top_up(population: pd.DataFrame, sample: pd.DataFrame, applies, plan: SamplePlan, label: str) -> pd.DataFrame:
    """Extend the sample for a control that only applies to a sub-population (e.g. High-risk cases),
    so that the control itself is tested on a statistically sufficient number of items."""
    eligible = population[applies(population)]
    have = sample[applies(sample)]
    need = min(plan.size, len(eligible)) - len(have)
    if need <= 0:
        return sample
    pool = eligible[~eligible.case_id.isin(sample.case_id)]
    rng = np.random.default_rng(plan.seed + 1)
    extra = pool.iloc[np.sort(rng.choice(len(pool), size=min(need, len(pool)), replace=False))]
    return pd.concat([sample, extra.assign(stratum=f"top-up {label}")])
