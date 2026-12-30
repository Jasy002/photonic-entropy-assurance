"""Basic format/operational checks for synthetic test batches.

These checks are not entropy estimation and are not NIST SP 800-90B validation.
Thresholds are deliberately labelled as demo-only. The integer counts are
stable integer inputs to the v0.3 health report in ``pea.health_policy``; this module is also the legacy MVP batch check.
"""
from __future__ import annotations

from dataclasses import dataclass

DEMO_HEALTH_POLICY_ID = "pea-health-demo-v1"


@dataclass(frozen=True)
class HealthReport:
    passed: bool
    sample_count: int
    unique_fraction: float
    saturation_fraction: float
    repeated_adjacent_fraction: float
    reasons: tuple[str, ...]
    unique_count: int = 0
    saturation_count: int = 0
    repeated_adjacent_count: int = 0


def assess_batch(payload: bytes) -> HealthReport:
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("payload must be bytes")
    payload = bytes(payload)
    reasons: list[str] = []
    n = len(payload)

    if n < 128:
        reasons.append("batch_too_small")

    if n == 0:
        return HealthReport(False, 0, 0.0, 0.0, 0.0, tuple(reasons + ["empty_batch"]))

    unique_count = len(set(payload))
    unique_fraction = unique_count / 256.0
    saturation_count = sum(1 for b in payload if b in (0, 255))
    saturation_fraction = saturation_count / n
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
        unique_count=unique_count,
        saturation_count=saturation_count,
        repeated_adjacent_count=repeated,
    )
