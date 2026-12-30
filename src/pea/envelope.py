"""Telemetry envelope policy for health policy v0.3 (software prototype).

An :class:`EnvelopePolicy` holds interpretable per-field limits and approved
configuration/calibration identifiers. Missing mandatory telemetry is FAIL,
never imputed. The default synthetic policy is a **demonstration** policy for
the synthetic fault generator; it is not calibrated on FONQP telemetry and
must not be presented as a real source envelope.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .telemetry import TelemetryVector, telemetry_digest

ENVELOPE_POLICY_ID = "pea-envelope-synthetic-v0.3"


class EnvelopePolicyError(ValueError):
    """Raised for an invalid envelope policy."""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _range(value: object, name: str) -> tuple[float, float]:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise EnvelopePolicyError(f"{name} must be a (low, high) pair")
    low, high = value
    for item in (low, high):
        if isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item):
            raise EnvelopePolicyError(f"{name} bounds must be finite numbers")
    low, high = float(low), float(high)
    if not low < high:
        raise EnvelopePolicyError(f"{name} requires low < high")
    return low, high


def _id_set(value: object, name: str) -> frozenset[str]:
    if isinstance(value, (str, bytes)):
        raise EnvelopePolicyError(f"{name} must be a set of identifiers, not a string")
    try:
        items = frozenset(value)  # type: ignore[arg-type]
    except TypeError as exc:
        raise EnvelopePolicyError(f"{name} must be an iterable of identifiers") from exc
    if not items or not all(isinstance(item, str) and item for item in items):
        raise EnvelopePolicyError(f"{name} must contain non-empty strings")
    return items


@dataclass(frozen=True)
class EnvelopePolicy:
    policy_id: str
    optical_power_dbm_range: tuple[float, float]
    temperature_c_range: tuple[float, float]
    detector_bias_v_range: tuple[float, float]
    max_adc_clipping_count: int
    max_calibration_age_s: int
    allowed_configuration_ids: frozenset[str]
    allowed_calibration_ids: frozenset[str]

    def __post_init__(self) -> None:
        if not isinstance(self.policy_id, str) or not self.policy_id:
            raise EnvelopePolicyError("policy_id must be a non-empty string")
        for name in ("optical_power_dbm_range", "temperature_c_range", "detector_bias_v_range"):
            object.__setattr__(self, name, _range(getattr(self, name), name))
        for name in ("max_adc_clipping_count", "max_calibration_age_s"):
            value = getattr(self, name)
            if not _is_int(value) or value < 0:
                raise EnvelopePolicyError(f"{name} must be a non-negative int")
        object.__setattr__(
            self, "allowed_configuration_ids", _id_set(self.allowed_configuration_ids, "allowed_configuration_ids")
        )
        object.__setattr__(
            self, "allowed_calibration_ids", _id_set(self.allowed_calibration_ids, "allowed_calibration_ids")
        )


# Demonstration policy for synthetic data only: arbitrary round numbers chosen
# to separate the synthetic fault cases; NOT calibrated on any real source.
SYNTHETIC_ENVELOPE_POLICY = EnvelopePolicy(
    policy_id=ENVELOPE_POLICY_ID,
    optical_power_dbm_range=(-12.0, -2.0),
    temperature_c_range=(18.0, 30.0),
    detector_bias_v_range=(2.8, 3.4),
    max_adc_clipping_count=0,
    max_calibration_age_s=7 * 24 * 3600,
    allowed_configuration_ids=frozenset({"synthetic-config-001"}),
    allowed_calibration_ids=frozenset({"synthetic-calibration-001"}),
)


@dataclass(frozen=True)
class EnvelopeResult:
    passed: bool
    reasons: tuple[str, ...]
    telemetry_digest: bytes
    policy_id: str


def evaluate_envelope(
    telemetry: TelemetryVector,
    policy: EnvelopePolicy = SYNTHETIC_ENVELOPE_POLICY,
    *,
    expected_batch_id: str | None = None,
    expected_sample_count: int | None = None,
    expected_configuration_id: str | None = None,
    expected_calibration_id: str | None = None,
) -> EnvelopeResult:
    """Evaluate telemetry against an envelope policy (fail-closed on missing values)."""
    if not isinstance(telemetry, TelemetryVector):
        raise TypeError("telemetry must be a TelemetryVector")
    if not isinstance(policy, EnvelopePolicy):
        raise TypeError("policy must be an EnvelopePolicy")

    reasons: list[str] = []
    if expected_batch_id is not None and telemetry.batch_id != expected_batch_id:
        reasons.append("telemetry_batch_id_mismatch")
    if expected_sample_count is not None and telemetry.sample_count != expected_sample_count:
        reasons.append("telemetry_sample_count_mismatch")

    checks = (
        ("optical_power_dbm", telemetry.optical_power_dbm, policy.optical_power_dbm_range),
        ("temperature_c", telemetry.temperature_c, policy.temperature_c_range),
        ("detector_bias_v", telemetry.detector_bias_v, policy.detector_bias_v_range),
    )
    for name, value, (low, high) in checks:
        if value is None:
            reasons.append(f"{name}_missing")
        elif not (low <= value <= high):
            reasons.append(f"{name}_out_of_range")

    if telemetry.adc_clipping_count is None:
        reasons.append("adc_clipping_missing")
    elif telemetry.adc_clipping_count > policy.max_adc_clipping_count:
        reasons.append("adc_clipping_exceeded")

    if telemetry.calibration_age_s is None:
        reasons.append("calibration_age_missing")
    elif telemetry.calibration_age_s > policy.max_calibration_age_s:
        reasons.append("calibration_age_exceeded")

    if telemetry.clock_status != "OK":
        reasons.append("clock_not_ok")
    if telemetry.pulse_status != "OK":
        reasons.append("pulse_not_ok")

    if telemetry.configuration_id not in policy.allowed_configuration_ids:
        reasons.append("configuration_not_approved")
    if telemetry.calibration_id not in policy.allowed_calibration_ids:
        reasons.append("calibration_not_approved")
    if expected_configuration_id is not None and telemetry.configuration_id != expected_configuration_id:
        reasons.append("telemetry_configuration_mismatch")
    if expected_calibration_id is not None and telemetry.calibration_id != expected_calibration_id:
        reasons.append("telemetry_calibration_mismatch")

    return EnvelopeResult(
        passed=(len(reasons) == 0),
        reasons=tuple(reasons),
        telemetry_digest=telemetry_digest(telemetry),
        policy_id=policy.policy_id,
    )
