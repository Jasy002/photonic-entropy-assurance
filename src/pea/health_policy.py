"""Health policy v0.3: batch checks, demonstration RCT/APT, telemetry envelope.

This module extends the demo-only batch checks with:

* a repetition count test (RCT) and an adaptive proportion test (APT) over
  bytes, with cutoffs derived under an **assumed** 8 bits/byte for uniform
  synthetic bytes and a stated false-positive target (alpha = 2^-20);
* an interpretable telemetry envelope (ranges, clipping, calibration age,
  clock/pulse status, approved configuration/calibration identifiers);
* a flat canonical report (``HealthAssessment``) whose digest is signed inside
  the v0.3 evidence record.

None of this is an entropy assessment, NIST SP 800-90B validation, or a
calibrated health policy for the FONQP photonic source. The RCT/APT cutoffs
are demonstration parameters for synthetic data; a real source requires
cutoffs derived from its measured entropy assessment, and envelope limits
require calibration on laboratory development sessions.
"""
from __future__ import annotations

import hashlib
import math
from bisect import bisect_left
from dataclasses import dataclass

import cbor2

from .envelope import SYNTHETIC_ENVELOPE_POLICY, EnvelopePolicy, evaluate_envelope
from .health import assess_batch
from .stats import binom_sf
from .telemetry import CLOCK_STATUSES, PULSE_STATUSES, TelemetryVector

HEALTH_POLICY_ID = "pea-health-envelope-v0.3"
HEALTH_REPORT_DOMAIN = b"pea-health-report-v0.3\x00"

# Demonstration test parameters (synthetic uniform-byte baseline only).
ASSUMED_H_BITS = 8.0
TEST_ALPHA = 2.0 ** -20
RCT_ALPHA = TEST_ALPHA
APT_WINDOW = 1024
APT_ALPHA = TEST_ALPHA


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _positive_int(value: object, name: str) -> int:
    if not _is_int(value) or value < 1:  # type: ignore[operator]
        raise ValueError(f"{name} must be a positive int")
    return value  # type: ignore[return-value]


def rct_cutoff(alpha: float = RCT_ALPHA, assumed_h_bits: float = ASSUMED_H_BITS) -> int:
    """NIST SP 800-90B-style RCT cutoff A = 1 + ceil(-log2(alpha) / H)."""
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1)")
    if isinstance(assumed_h_bits, bool) or not isinstance(assumed_h_bits, (int, float)) or assumed_h_bits <= 0:
        raise ValueError("assumed_h_bits must be > 0")
    return 1 + math.ceil(-math.log2(alpha) / assumed_h_bits)


def apt_cutoff(
    window: int = APT_WINDOW, alpha: float = APT_ALPHA, assumed_h_bits: float = ASSUMED_H_BITS
) -> int:
    """Smallest C with P(Binomial(window, 2^-H) >= C) <= alpha (SP 800-90B-style APT)."""
    _positive_int(window, "window")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1)")
    if isinstance(assumed_h_bits, bool) or not isinstance(assumed_h_bits, (int, float)) or assumed_h_bits <= 0:
        raise ValueError("assumed_h_bits must be > 0")
    p = 2.0 ** (-float(assumed_h_bits))
    for cutoff in range(1, window + 1):
        if binom_sf(cutoff, window, p) <= alpha:
            return cutoff
    return window + 1


DEFAULT_RCT_CUTOFF = rct_cutoff()
DEFAULT_APT_CUTOFF = apt_cutoff()


def rct_max_run(payload: bytes) -> int:
    """Longest run of identical consecutive bytes (0 for empty input)."""
    payload = bytes(payload)
    if not payload:
        return 0
    best = cur = 1
    for index in range(1, len(payload)):
        if payload[index] == payload[index - 1]:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 1
    return best


def apt_max_count(payload: bytes, window: int = APT_WINDOW) -> int:
    """Maximum count of the first sample of any full window (sliding APT statistic)."""
    _positive_int(window, "window")
    payload = bytes(payload)
    n = len(payload)
    if n < window:
        raise ValueError("payload shorter than APT window")
    positions: dict[int, list[int]] = {}
    for index, byte in enumerate(payload):
        positions.setdefault(byte, []).append(index)
    best = 0
    for start in range(0, n - window + 1):
        ref = payload[start]
        slots = positions[ref]
        count = bisect_left(slots, start + window) - bisect_left(slots, start)
        if count > best:
            best = count
    return best


@dataclass(frozen=True)
class HealthAssessment:
    """Flat v0.3 health report; all fields are bound by ``health_report_digest``."""

    policy_id: str
    passed: bool
    batch_passed: bool
    sample_count: int
    unique_count: int
    saturation_count: int
    repeated_adjacent_count: int
    rct_cutoff: int
    rct_max_run: int
    rct_passed: bool
    apt_window: int
    apt_cutoff: int
    apt_max_count: int
    apt_passed: bool
    envelope_passed: bool
    telemetry_digest: bytes
    calibration_age_s: int | None
    clock_status: str
    pulse_status: str
    reasons: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.policy_id, str) or not self.policy_id:
            raise ValueError("policy_id must be a non-empty string")
        for name in ("passed", "batch_passed", "rct_passed", "apt_passed", "envelope_passed"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be bool")
        for name in (
            "sample_count",
            "unique_count",
            "saturation_count",
            "repeated_adjacent_count",
            "rct_cutoff",
            "rct_max_run",
            "apt_window",
            "apt_cutoff",
            "apt_max_count",
        ):
            value = getattr(self, name)
            if not _is_int(value) or value < 0:
                raise ValueError(f"{name} must be a non-negative int")
        if not isinstance(self.telemetry_digest, bytes) or len(self.telemetry_digest) != 32:
            raise ValueError("telemetry_digest must be 32 bytes")
        if self.calibration_age_s is not None and (not _is_int(self.calibration_age_s) or self.calibration_age_s < 0):
            raise ValueError("calibration_age_s must be None or a non-negative int")
        if self.clock_status not in CLOCK_STATUSES:
            raise ValueError(f"clock_status must be one of {sorted(CLOCK_STATUSES)}")
        if self.pulse_status not in PULSE_STATUSES:
            raise ValueError(f"pulse_status must be one of {sorted(PULSE_STATUSES)}")
        if not isinstance(self.reasons, tuple) or not all(isinstance(r, str) and r for r in self.reasons):
            raise ValueError("reasons must be a tuple of non-empty strings")
        if self.passed != (len(self.reasons) == 0):
            raise ValueError("passed must equal (len(reasons) == 0)")


def assess_health(
    payload: bytes,
    telemetry: TelemetryVector,
    *,
    expected_batch_id: str,
    policy: EnvelopePolicy = SYNTHETIC_ENVELOPE_POLICY,
    health_policy_id: str = HEALTH_POLICY_ID,
    rct_cutoff_value: int = DEFAULT_RCT_CUTOFF,
    apt_window: int = APT_WINDOW,
    apt_cutoff_value: int = DEFAULT_APT_CUTOFF,
    expected_configuration_id: str | None = None,
    expected_calibration_id: str | None = None,
) -> HealthAssessment:
    """Run the v0.3 health policy on synthetic payload + telemetry (fail-closed)."""
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("payload must be bytes")
    payload = bytes(payload)
    if not isinstance(telemetry, TelemetryVector):
        raise TypeError("telemetry must be a TelemetryVector")
    if not isinstance(policy, EnvelopePolicy):
        raise TypeError("policy must be an EnvelopePolicy")
    if not isinstance(expected_batch_id, str) or not expected_batch_id:
        raise ValueError("expected_batch_id must be a non-empty string")
    if not isinstance(health_policy_id, str) or not health_policy_id:
        raise ValueError("health_policy_id must be a non-empty string")
    _positive_int(rct_cutoff_value, "rct_cutoff_value")
    _positive_int(apt_window, "apt_window")
    _positive_int(apt_cutoff_value, "apt_cutoff_value")

    batch = assess_batch(payload)
    reasons: list[str] = list(batch.reasons)
    n = batch.sample_count

    # Repetition count test: fail when the longest run reaches the cutoff.
    max_run = rct_max_run(payload)
    rct_reasons: list[str] = []
    if n < rct_cutoff_value:
        # Fewer samples than the cutoff can never demonstrate a failing run, so a
        # short batch is untestable for the RCT and fails closed.
        rct_reasons.append("rct_insufficient_samples")
    elif max_run >= rct_cutoff_value:
        rct_reasons.append("rct_failed")
    reasons.extend(rct_reasons)

    # Adaptive proportion test over sliding windows.
    max_count = 0
    apt_reasons: list[str] = []
    if n < apt_window:
        apt_reasons.append("apt_insufficient_samples")
    else:
        max_count = apt_max_count(payload, apt_window)
        if max_count >= apt_cutoff_value:
            apt_reasons.append("apt_failed")
    reasons.extend(apt_reasons)

    envelope = evaluate_envelope(
        telemetry,
        policy,
        expected_batch_id=expected_batch_id,
        expected_sample_count=n,
        expected_configuration_id=expected_configuration_id,
        expected_calibration_id=expected_calibration_id,
    )
    reasons.extend(envelope.reasons)

    return HealthAssessment(
        policy_id=health_policy_id,
        passed=(len(reasons) == 0),
        batch_passed=batch.passed,
        sample_count=n,
        unique_count=batch.unique_count,
        saturation_count=batch.saturation_count,
        repeated_adjacent_count=batch.repeated_adjacent_count,
        rct_cutoff=rct_cutoff_value,
        rct_max_run=max_run,
        rct_passed=(len(rct_reasons) == 0),
        apt_window=apt_window,
        apt_cutoff=apt_cutoff_value,
        apt_max_count=max_count,
        apt_passed=(len(apt_reasons) == 0),
        envelope_passed=envelope.passed,
        telemetry_digest=envelope.telemetry_digest,
        calibration_age_s=telemetry.calibration_age_s,
        clock_status=telemetry.clock_status,
        pulse_status=telemetry.pulse_status,
        reasons=tuple(reasons),
    )


def health_report_body(report: HealthAssessment, policy_id: str | None = None) -> dict:
    """Canonical body (restricted CBOR types: ints, bools, text, bytes, null, lists, maps)."""
    if not isinstance(report, HealthAssessment):
        raise TypeError("report must be a HealthAssessment")
    pid = report.policy_id if policy_id is None else policy_id
    if not isinstance(pid, str) or not pid:
        raise ValueError("policy_id must be a non-empty string")
    return {
        "policy_id": pid,
        "passed": report.passed,
        "batch_passed": report.batch_passed,
        "sample_count": report.sample_count,
        "unique_count": report.unique_count,
        "saturation_count": report.saturation_count,
        "repeated_adjacent_count": report.repeated_adjacent_count,
        "rct_cutoff": report.rct_cutoff,
        "rct_max_run": report.rct_max_run,
        "rct_passed": report.rct_passed,
        "apt_window": report.apt_window,
        "apt_cutoff": report.apt_cutoff,
        "apt_max_count": report.apt_max_count,
        "apt_passed": report.apt_passed,
        "envelope_passed": report.envelope_passed,
        "telemetry_digest": report.telemetry_digest,
        "calibration_age_s": report.calibration_age_s,
        "clock_status": report.clock_status,
        "pulse_status": report.pulse_status,
        "reasons": list(report.reasons),
    }


def health_report_digest(report: HealthAssessment, policy_id: str | None = None) -> bytes:
    """SHA-256 of the domain-separated canonical CBOR health report body."""
    body = health_report_body(report, policy_id)
    return hashlib.sha256(HEALTH_REPORT_DOMAIN + cbor2.dumps(body, canonical=True)).digest()
