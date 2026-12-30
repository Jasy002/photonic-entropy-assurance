"""Exact binomial statistics for the synthetic health-policy evaluation.

Used for Clopper-Pearson confidence intervals, binomial tail cutoffs for the
demonstration RCT/APT parameters, and the pre-registered sample-size anchors.
No scipy dependency; all sums are evaluated in log space for stability.
"""
from __future__ import annotations

import math

__all__ = [
    "binom_cdf",
    "binom_sf",
    "clopper_pearson",
    "clopper_pearson_lower_one_sided",
    "clopper_pearson_upper_one_sided",
    "rule_of_three_upper",
]


def _validate_n_p(n: int, p: float) -> None:
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative int")
    if isinstance(p, bool) or not isinstance(p, (int, float)):
        raise ValueError("p must be a real number in [0, 1]")
    if not math.isfinite(p) or p < 0.0 or p > 1.0:
        raise ValueError("p must be in [0, 1]")


def _validate_kn(k: int, n: int) -> None:
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be a positive int")
    if not isinstance(k, int) or isinstance(k, bool) or k < 0 or k > n:
        raise ValueError("k must be an int with 0 <= k <= n")


def _log_binom_pmf(i: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 0.0 if i == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if i == n else -math.inf
    return (
        math.lgamma(n + 1)
        - math.lgamma(i + 1)
        - math.lgamma(n - i + 1)
        + i * math.log(p)
        + (n - i) * math.log1p(-p)
    )


def binom_cdf(k: int, n: int, p: float) -> float:
    """Return P(X <= k) for X ~ Binomial(n, p)."""
    _validate_n_p(n, p)
    if not isinstance(k, int) or isinstance(k, bool):
        raise ValueError("k must be an int")
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    terms = (math.exp(_log_binom_pmf(i, n, p)) for i in range(0, k + 1))
    return min(1.0, math.fsum(terms))


def binom_sf(k: int, n: int, p: float) -> float:
    """Return P(X >= k) for X ~ Binomial(n, p)."""
    _validate_n_p(n, p)
    if not isinstance(k, int) or isinstance(k, bool):
        raise ValueError("k must be an int")
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    terms = (math.exp(_log_binom_pmf(i, n, p)) for i in range(k, n + 1))
    return min(1.0, math.fsum(terms))


def _bisect_increasing(func, target: float) -> float:
    """Solve func(p) = target for a non-decreasing func on [0, 1] (e.g. P(X >= k))."""
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if func(mid) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _bisect_decreasing(func, target: float) -> float:
    """Solve func(p) = target for a non-increasing func on [0, 1] (e.g. P(X <= k))."""
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if func(mid) > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _validate_conf(confidence: float) -> None:
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise ValueError("confidence must be a real number in (0, 1)")
    if not math.isfinite(confidence) or not (0.0 < confidence < 1.0):
        raise ValueError("confidence must be in (0, 1)")


def clopper_pearson(k: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Two-sided exact (equal-tailed) Clopper-Pearson interval for k successes in n trials."""
    _validate_kn(k, n)
    _validate_conf(confidence)
    alpha = 1.0 - confidence
    # P(X >= k) is increasing in p; P(X <= k) is decreasing in p.
    lower = 0.0 if k == 0 else _bisect_increasing(lambda p: binom_sf(k, n, p), alpha / 2.0)
    upper = 1.0 if k == n else _bisect_decreasing(lambda p: binom_cdf(k, n, p), alpha / 2.0)
    return lower, upper


def clopper_pearson_lower_one_sided(k: int, n: int, confidence: float = 0.95) -> float:
    """One-sided exact lower bound: P_p(X >= k) = 1 - confidence."""
    _validate_kn(k, n)
    _validate_conf(confidence)
    if k == 0:
        return 0.0
    return _bisect_increasing(lambda p: binom_sf(k, n, p), 1.0 - confidence)


def clopper_pearson_upper_one_sided(k: int, n: int, confidence: float = 0.95) -> float:
    """One-sided exact upper bound: P_p(X <= k) = 1 - confidence."""
    _validate_kn(k, n)
    _validate_conf(confidence)
    if k == n:
        return 1.0
    return _bisect_decreasing(lambda p: binom_cdf(k, n, p), 1.0 - confidence)


def rule_of_three_upper(n: int) -> float:
    """Approximate one-sided 95% upper bound 3/n for zero observed events (not exact)."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be a positive int")
    return min(1.0, 3.0 / n)
