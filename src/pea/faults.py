"""Deterministic synthetic/simulated fault cases for health policy v0.3.

Execution labels follow the experiment matrix and data dictionary:

* ``SYNTHETIC`` — software-generated payload or metadata fault;
* ``SIMULATED`` — software emulation of an instrument/hardware-level fault.

Nothing here is a physical measurement, a laboratory perturbation, or evidence
about the FONQP source. Fault classes cover E0 (nominal) and E2–E6 of the
experiment matrix; E1/E7–E12 belong to the gate/protocol and are exercised in
the protocol tests. Reordering of samples is **not** claimed to be detectable
by statistical health tests or a digest alone; it needs host-lab sequence
instrumentation and is documented as not covered.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, replace

from .envelope import SYNTHETIC_ENVELOPE_POLICY, EnvelopePolicy
from .source import SyntheticBatch, SyntheticSource
from .telemetry import TelemetryVector

DEFAULT_BATCH_SIZE = 2048
DEFAULT_SESSION_PREFIX = "syn-session"

FAULT_DESCRIPTIONS = {
    "E0": "Nominal synthetic batch with in-range synthetic telemetry",
    "E2": "Simulated optical attenuation / thermal drift / missing optical-power telemetry",
    "E3": "Simulated ADC clipping: payload extremes plus clipping counter",
    "E4": "Synthetic stuck run (RCT) or repeated dominant value (APT)",
    "E5": "Synthetic missing samples (count mismatch) or simulated clock/pulse status fault",
    "E6": "Synthetic metadata fault: stale or unapproved calibration, unapproved configuration",
}

FAULT_VARIANTS: dict[str, tuple[str, ...]] = {
    "E0": ("normal",),
    "E2": ("attenuation", "thermal_drift", "missing_optical_power"),
    "E3": ("adc_clipping",),
    "E4": ("stuck_run", "repeated_pattern"),
    "E5": ("missing_samples", "clock_lost", "pulse_degraded"),
    "E6": ("stale_calibration", "calibration_not_approved", "configuration_not_approved"),
}

FAULT_CLASSES = tuple(FAULT_VARIANTS)


@dataclass(frozen=True)
class FaultCase:
    fault_id: str
    variant: str
    execution_label: str  # "SYNTHETIC" or "SIMULATED"
    description: str
    batch: SyntheticBatch
    telemetry: TelemetryVector
    expected_detection: bool
    expected_reason: str | None


def _inset(bounds: tuple[float, float], fraction: float = 0.10) -> tuple[float, float]:
    low, high = bounds
    margin = (high - low) * fraction
    return low + margin, high - margin


def normal_telemetry(
    batch: SyntheticBatch,
    *,
    rng: random.Random,
    policy: EnvelopePolicy = SYNTHETIC_ENVELOPE_POLICY,
    session_id: str = f"{DEFAULT_SESSION_PREFIX}-001",
) -> TelemetryVector:
    """Generate in-range synthetic telemetry for a batch (SYNTHETIC, not a measurement)."""
    configuration_id = sorted(policy.allowed_configuration_ids)[0]
    calibration_id = sorted(policy.allowed_calibration_ids)[0]
    max_age = min(24 * 3600, policy.max_calibration_age_s)
    return TelemetryVector(
        session_id=session_id,
        batch_id=batch.batch_id,
        sample_count=len(batch.payload),
        optical_power_dbm=round(rng.uniform(*_inset(policy.optical_power_dbm_range)), 3),
        temperature_c=round(rng.uniform(*_inset(policy.temperature_c_range)), 3),
        detector_bias_v=round(rng.uniform(*_inset(policy.detector_bias_v_range)), 4),
        adc_clipping_count=0,
        clock_status="OK",
        pulse_status="OK",
        configuration_id=configuration_id,
        calibration_id=calibration_id,
        calibration_age_s=rng.randint(0, max_age),
    )


def _case(
    master_seed: int,
    index: int,
    fault_id: str,
    variant: str,
    *,
    policy: EnvelopePolicy,
) -> FaultCase:
    rng = random.Random(f"pea-health-v0.3:{master_seed}:{fault_id}:{index}:{variant}")
    source = SyntheticSource(seed=rng.randrange(0, 2**32))
    job_id = f"job-{fault_id}-{index:06d}"
    batch = source.acquire(job_id, DEFAULT_BATCH_SIZE)
    session_id = f"{DEFAULT_SESSION_PREFIX}-{fault_id}-{index:06d}"
    telemetry = normal_telemetry(batch, rng=rng, policy=policy, session_id=session_id)
    payload = bytearray(batch.payload)
    label = "SYNTHETIC"
    description = FAULT_DESCRIPTIONS[fault_id]
    expected_detection = fault_id != "E0"
    expected_reason: str | None = None

    if fault_id == "E0":
        pass
    elif fault_id == "E2":
        label = "SIMULATED"
        if variant == "attenuation":
            low = policy.optical_power_dbm_range[0]
            telemetry = replace(telemetry, optical_power_dbm=round(low - rng.uniform(0.5, 4.0), 3))
            expected_reason = "optical_power_dbm_out_of_range"
        elif variant == "thermal_drift":
            high = policy.temperature_c_range[1]
            telemetry = replace(telemetry, temperature_c=round(high + rng.uniform(0.5, 8.0), 3))
            expected_reason = "temperature_c_out_of_range"
        elif variant == "missing_optical_power":
            label = "SYNTHETIC"
            telemetry = replace(telemetry, optical_power_dbm=None)
            expected_reason = "optical_power_dbm_missing"
    elif fault_id == "E3":
        label = "SIMULATED"
        for order, position in enumerate(range(0, len(payload), 8)):
            payload[position] = 0xFF if order % 2 else 0x00
        telemetry = replace(
            telemetry,
            adc_clipping_count=policy.max_adc_clipping_count + rng.randint(1, 64),
        )
        expected_reason = "adc_clipping_exceeded"
    elif fault_id == "E4":
        if variant == "stuck_run":
            start = rng.randint(0, len(payload) - 64)
            value = rng.randrange(256)
            payload[start : start + 64] = bytes([value]) * 64
            expected_reason = "rct_failed"
        elif variant == "repeated_pattern":
            for position in range(0, len(payload), 16):
                payload[position] = 0x42
            expected_reason = "apt_failed"
    elif fault_id == "E5":
        if variant == "missing_samples":
            payload = payload[:-32]
            # Telemetry still reports the expected acquisition count.
            expected_reason = "telemetry_sample_count_mismatch"
        elif variant == "clock_lost":
            label = "SIMULATED"
            telemetry = replace(telemetry, clock_status="LOST")
            expected_reason = "clock_not_ok"
        elif variant == "pulse_degraded":
            label = "SIMULATED"
            telemetry = replace(telemetry, pulse_status="DEGRADED")
            expected_reason = "pulse_not_ok"
    elif fault_id == "E6":
        if variant == "stale_calibration":
            telemetry = replace(
                telemetry,
                calibration_age_s=policy.max_calibration_age_s + rng.randint(3600, 3 * 86400),
            )
            expected_reason = "calibration_age_exceeded"
        elif variant == "calibration_not_approved":
            telemetry = replace(telemetry, calibration_id="synthetic-calibration-999")
            expected_reason = "calibration_not_approved"
        elif variant == "configuration_not_approved":
            telemetry = replace(telemetry, configuration_id="synthetic-config-999")
            expected_reason = "configuration_not_approved"
    else:  # pragma: no cover - guarded by generate_case
        raise ValueError(f"unknown fault id: {fault_id}")

    if not expected_detection and expected_reason is not None:
        raise AssertionError("E0 must not carry an expected failure reason")
    if expected_detection and expected_reason is None:  # pragma: no cover
        raise AssertionError(f"fault {fault_id}/{variant} must define an expected reason")

    forged_batch = replace(batch, payload=bytes(payload))
    return FaultCase(
        fault_id=fault_id,
        variant=variant,
        execution_label=label,
        description=description,
        batch=forged_batch,
        telemetry=telemetry,
        expected_detection=expected_detection,
        expected_reason=expected_reason,
    )


def generate_case(
    master_seed: int,
    index: int,
    fault_id: str,
    variant: str | None = None,
    *,
    policy: EnvelopePolicy = SYNTHETIC_ENVELOPE_POLICY,
) -> FaultCase:
    """Generate one deterministic fault case; variant cycles when omitted."""
    if fault_id not in FAULT_VARIANTS:
        raise ValueError(f"fault_id must be one of {FAULT_CLASSES}")
    if not isinstance(index, int) or isinstance(index, bool) or index < 0:
        raise ValueError("index must be a non-negative int")
    variants = FAULT_VARIANTS[fault_id]
    chosen = variants[index % len(variants)] if variant is None else variant
    if chosen not in variants:
        raise ValueError(f"variant for {fault_id} must be one of {variants}")
    return _case(master_seed, index, fault_id, chosen, policy=policy)


def generate_cases(
    fault_id: str,
    n: int,
    *,
    seed: int = 20261231,
    policy: EnvelopePolicy = SYNTHETIC_ENVELOPE_POLICY,
) -> list[FaultCase]:
    """Generate n deterministic cases for a fault class, cycling variants."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be a positive int")
    return [generate_case(seed, index, fault_id, policy=policy) for index in range(n)]
