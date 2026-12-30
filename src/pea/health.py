"""Basic format/operational checks for synthetic test batches.

These checks are not entropy estimation and are not NIST SP 800-90B validation.
Thresholds are deliberately labelled as demo-only.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class HealthReport:
    passed: bool
    sample_count: int
    unique_fraction: float
    saturation_fraction: float
    repeated_adjacent_fraction: float
    reasons: tuple[str, ...]


def assess_batch(payload: bytes) -> HealthReport:
    reasons = []
    n = len(payload)

    if n < 128:
        reasons.append("batch_too_small")

    if n == 0:
        return HealthReport(False, 0, 0.0, 0.0, 0.0, tuple(reasons + ["empty_batch"]))

    unique_fraction = len(set(payload)) / 256.0
    saturation_fraction = sum(1 for b in payload if b in (0, 255)) / n
    repeated = sum(1 for i in range(1, n) if payload[i] == payload[i - 1])
    repeated_adjacent_fraction = repeated / max(1, n - 1)

    # DEMO-ONLY checks; calibrate from real source telemetry before research use.
    if unique_fraction < 0.20:
        reasons.append("low_byte_diversity_demo_check")
    if saturation_fraction > 0.05:
        reasons.append("high_extreme_byte_fraction_demo_check")
    if repeated_adjacent_fraction > 0.10:
        reasons.append("high_adjacent_repeat_fraction_demo_check")

    return HealthReport(
        passed=(len(reasons) == 0),
        sample_count=n,
        unique_fraction=unique_fraction,
        saturation_fraction=saturation_fraction,
        repeated_adjacent_fraction=repeated_adjacent_fraction,
        reasons=tuple(reasons),
    )
