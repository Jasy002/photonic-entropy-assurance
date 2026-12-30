"""Telemetry vectors for health policy v0.3 (software prototype).

Fields follow ``docs/data_dictionary/DATA_DICTIONARY.md``. Values in this
repository are synthetic or simulated, never laboratory measurements; the
fields marked TBC in the data dictionary stay optional (``None``) until the
host laboratory confirms what can actually be instrumented. Missing mandatory
telemetry is a FAIL condition in the envelope policy, never imputed.

``telemetry_digest`` is SHA-256 over canonical CBOR of ``to_map()``. Floats
are used only for physical-unit readings here; the restricted evidence-record
profile excludes floats, while the health assessment binds the raw telemetry
by this digest.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

import cbor2

TELEMETRY_SCHEMA = "pea-telemetry/0.1"
CLOCK_STATUSES = frozenset({"OK", "LOST", "UNKNOWN"})
PULSE_STATUSES = frozenset({"OK", "DEGRADED", "UNKNOWN"})
MANDATORY_MEASUREMENTS = (
    "optical_power_dbm",
    "temperature_c",
    "detector_bias_v",
    "adc_clipping_count",
    "calibration_age_s",
)


class TelemetryError(ValueError):
    """Raised for a malformed telemetry vector."""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise TelemetryError(f"{name} must be a non-empty string")
    return value


def _require_int_or_none(value: object, name: str, *, minimum: int = 0) -> int | None:
    if value is None:
        return None
    if not _is_int(value) or value < minimum:  # type: ignore[operator]
        raise TelemetryError(f"{name} must be None or an int >= {minimum}")
    return value  # type: ignore[return-value]


def _require_float_or_none(value: object, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TelemetryError(f"{name} must be None or a finite number")
    value = float(value)
    if not math.isfinite(value):
        raise TelemetryError(f"{name} must be finite")
    return value


@dataclass(frozen=True)
class TelemetryVector:
    """One telemetry observation for a batch. Synthetic/simulated in this repo."""

    session_id: str
    batch_id: str
    sample_count: int
    optical_power_dbm: float | None
    temperature_c: float | None
    detector_bias_v: float | None
    adc_clipping_count: int | None
    clock_status: str
    pulse_status: str
    configuration_id: str
    calibration_id: str
    calibration_age_s: int | None
    schema_version: str = TELEMETRY_SCHEMA

    def __post_init__(self) -> None:
        _require_text(self.session_id, "session_id")
        _require_text(self.batch_id, "batch_id")
        if not _is_int(self.sample_count) or self.sample_count < 0:
            raise TelemetryError("sample_count must be a non-negative int")
        for name in ("optical_power_dbm", "temperature_c", "detector_bias_v"):
            # Normalise ints to float so the canonical telemetry map is stable.
            object.__setattr__(self, name, _require_float_or_none(getattr(self, name), name))
        _require_int_or_none(self.adc_clipping_count, "adc_clipping_count")
        if self.clock_status not in CLOCK_STATUSES:
            raise TelemetryError(f"clock_status must be one of {sorted(CLOCK_STATUSES)}")
        if self.pulse_status not in PULSE_STATUSES:
            raise TelemetryError(f"pulse_status must be one of {sorted(PULSE_STATUSES)}")
        _require_text(self.configuration_id, "configuration_id")
        _require_text(self.calibration_id, "calibration_id")
        _require_int_or_none(self.calibration_age_s, "calibration_age_s")
        if self.schema_version != TELEMETRY_SCHEMA:
            raise TelemetryError(f"schema_version must be {TELEMETRY_SCHEMA!r}")

    def missing_measurements(self) -> tuple[str, ...]:
        """Mandatory measurement names whose value is None (UNKNOWN/missing)."""
        return tuple(name for name in MANDATORY_MEASUREMENTS if getattr(self, name) is None)


def telemetry_to_map(telemetry: TelemetryVector) -> dict:
    if not isinstance(telemetry, TelemetryVector):
        raise TelemetryError("telemetry must be a TelemetryVector")
    return {
        "schema_version": telemetry.schema_version,
        "session_id": telemetry.session_id,
        "batch_id": telemetry.batch_id,
        "sample_count": telemetry.sample_count,
        "optical_power_dbm": telemetry.optical_power_dbm,
        "temperature_c": telemetry.temperature_c,
        "detector_bias_v": telemetry.detector_bias_v,
        "adc_clipping_count": telemetry.adc_clipping_count,
        "clock_status": telemetry.clock_status,
        "pulse_status": telemetry.pulse_status,
        "configuration_id": telemetry.configuration_id,
        "calibration_id": telemetry.calibration_id,
        "calibration_age_s": telemetry.calibration_age_s,
    }


def telemetry_digest(telemetry: TelemetryVector) -> bytes:
    """SHA-256 over canonical CBOR of the telemetry map (floats allowed, finite)."""
    return hashlib.sha256(cbor2.dumps(telemetry_to_map(telemetry), canonical=True)).digest()
