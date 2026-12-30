"""Tests for health policy v0.3: telemetry, envelope, RCT/APT, synthetic faults."""
from __future__ import annotations

import hashlib
import math
import random
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cbor2

from pea.envelope import (
    ENVELOPE_POLICY_ID,
    SYNTHETIC_ENVELOPE_POLICY,
    EnvelopePolicy,
    EnvelopePolicyError,
    evaluate_envelope,
)
from pea.faults import (
    FAULT_CLASSES,
    FAULT_VARIANTS,
    generate_case,
    generate_cases,
    normal_telemetry,
)
from pea.health_policy import (
    APT_ALPHA,
    APT_WINDOW,
    ASSUMED_H_BITS,
    DEFAULT_APT_CUTOFF,
    DEFAULT_RCT_CUTOFF,
    HEALTH_POLICY_ID,
    RCT_ALPHA,
    HealthAssessment,
    apt_cutoff,
    apt_max_count,
    assess_health,
    health_report_body,
    health_report_digest,
    rct_cutoff,
    rct_max_run,
)
from pea.source import SyntheticSource
from pea.telemetry import (
    TELEMETRY_SCHEMA,
    TelemetryError,
    TelemetryVector,
    telemetry_digest,
    telemetry_to_map,
)

def _telemetry(batch, **overrides):
    base = dict(
        session_id="syn-session-test",
        batch_id=batch.batch_id,
        sample_count=len(batch.payload),
        optical_power_dbm=-5.0,
        temperature_c=22.0,
        detector_bias_v=3.0,
        adc_clipping_count=0,
        clock_status="OK",
        pulse_status="OK",
        configuration_id="synthetic-config-001",
        calibration_id="synthetic-calibration-001",
        calibration_age_s=60,
    )
    base.update(overrides)
    return TelemetryVector(**base)


class TelemetryTests(unittest.TestCase):
    def test_valid_vector_and_missing_measurements(self):
        t = _telemetry(replace(SyntheticSource(1).acquire("job", 64), batch_id="syn-batch-000001"))
        self.assertEqual(t.missing_measurements(), ())
        self.assertEqual(t.schema_version, TELEMETRY_SCHEMA)
        missing = replace(t, optical_power_dbm=None, adc_clipping_count=None)
        self.assertEqual(missing.missing_measurements(), ("optical_power_dbm", "adc_clipping_count"))
        self.assertIsInstance(t.optical_power_dbm, float)

    def test_int_readings_are_normalised_to_float(self):
        batch = SyntheticSource(1).acquire("job", 64)
        t = _telemetry(batch, optical_power_dbm=-5, temperature_c=22, detector_bias_v=3)
        for name in ("optical_power_dbm", "temperature_c", "detector_bias_v"):
            self.assertIsInstance(getattr(t, name), float)
        self.assertEqual(telemetry_digest(t), telemetry_digest(_telemetry(batch, optical_power_dbm=-5.0, temperature_c=22.0, detector_bias_v=3.0)))

    def test_validation_rejects_bad_values(self):
        batch = SyntheticSource(1).acquire("job", 64)
        bad_overrides = [
            {"session_id": ""},
            {"batch_id": ""},
            {"sample_count": -1},
            {"sample_count": True},
            {"sample_count": 1.0},
            {"optical_power_dbm": True},
            {"optical_power_dbm": float("nan")},
            {"optical_power_dbm": float("inf")},
            {"temperature_c": "22"},
            {"detector_bias_v": float("-inf")},
            {"adc_clipping_count": -1},
            {"adc_clipping_count": 1.5},
            {"clock_status": "ok"},
            {"pulse_status": "UNKNOWNISH"},
            {"configuration_id": ""},
            {"calibration_id": 5},
            {"calibration_age_s": -1},
            {"calibration_age_s": True},
            {"schema_version": "pea-telemetry/9.9"},
        ]
        for overrides in bad_overrides:
            with self.subTest(overrides=overrides):
                with self.assertRaises(TelemetryError):
                    _telemetry(batch, **overrides)

    def test_digest_is_canonical_and_sensitive(self):
        batch = SyntheticSource(1).acquire("job", 64)
        t = _telemetry(batch)
        digest = telemetry_digest(t)
        self.assertEqual(len(digest), 32)
        self.assertEqual(digest, telemetry_digest(replace(t)))
        decoded = cbor2.loads(cbor2.dumps(telemetry_to_map(t), canonical=True))
        self.assertEqual(decoded["batch_id"], batch.batch_id)
        self.assertEqual(decoded["temperature_c"], 22.0)
        self.assertNotEqual(digest, telemetry_digest(replace(t, temperature_c=22.001)))
        self.assertNotEqual(digest, telemetry_digest(replace(t, adc_clipping_count=1)))
        self.assertNotEqual(digest, telemetry_digest(replace(t, calibration_age_s=None)))
        with self.assertRaises(TelemetryError):
            telemetry_digest("not telemetry")  # type: ignore[arg-type]

    def test_digest_changes_when_any_field_changes(self):
        batch = SyntheticSource(1).acquire("job", 64)
        t = _telemetry(batch)
        base = telemetry_digest(t)
        changes = {
            "session_id": "syn-session-other",
            "sample_count": 65,
            "optical_power_dbm": -5.5,
            "temperature_c": 23.5,
            "detector_bias_v": 3.1,
            "adc_clipping_count": 1,
            "clock_status": "LOST",
            "pulse_status": "DEGRADED",
            "configuration_id": "synthetic-config-002",
            "calibration_id": "synthetic-calibration-002",
            "calibration_age_s": 61,
        }
        for name, value in changes.items():
            with self.subTest(field=name):
                self.assertNotEqual(base, telemetry_digest(replace(t, **{name: value})))


class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.batch = SyntheticSource(7).acquire("job-env", 128)
        self.t = _telemetry(self.batch)

    def test_synthetic_policy_passes_nominal_telemetry(self):
        result = evaluate_envelope(self.t, expected_batch_id=self.batch.batch_id)
        self.assertTrue(result.passed, result.reasons)
        self.assertEqual(result.reasons, ())
        self.assertEqual(result.policy_id, ENVELOPE_POLICY_ID)
        self.assertEqual(result.telemetry_digest, telemetry_digest(self.t))

    def test_boundaries_are_inclusive(self):
        p = SYNTHETIC_ENVELOPE_POLICY
        for field, bounds in (
            ("optical_power_dbm", p.optical_power_dbm_range),
            ("temperature_c", p.temperature_c_range),
            ("detector_bias_v", p.detector_bias_v_range),
        ):
            for value in bounds:
                with self.subTest(field=field, value=value):
                    self.assertTrue(evaluate_envelope(replace(self.t, **{field: value})).passed)
        self.assertTrue(evaluate_envelope(replace(self.t, adc_clipping_count=p.max_adc_clipping_count)).passed)
        self.assertTrue(evaluate_envelope(replace(self.t, calibration_age_s=p.max_calibration_age_s)).passed)

    def test_each_fault_produces_its_reason(self):
        cases = [
            ({"optical_power_dbm": -12.001}, "optical_power_dbm_out_of_range"),
            ({"temperature_c": 30.001}, "temperature_c_out_of_range"),
            ({"detector_bias_v": 2.7999}, "detector_bias_v_out_of_range"),
            ({"optical_power_dbm": None}, "optical_power_dbm_missing"),
            ({"temperature_c": None}, "temperature_c_missing"),
            ({"detector_bias_v": None}, "detector_bias_v_missing"),
            ({"adc_clipping_count": 1}, "adc_clipping_exceeded"),
            ({"adc_clipping_count": None}, "adc_clipping_missing"),
            ({"calibration_age_s": SYNTHETIC_ENVELOPE_POLICY.max_calibration_age_s + 1}, "calibration_age_exceeded"),
            ({"calibration_age_s": None}, "calibration_age_missing"),
            ({"clock_status": "LOST"}, "clock_not_ok"),
            ({"clock_status": "UNKNOWN"}, "clock_not_ok"),
            ({"pulse_status": "DEGRADED"}, "pulse_not_ok"),
            ({"pulse_status": "UNKNOWN"}, "pulse_not_ok"),
            ({"configuration_id": "synthetic-config-999"}, "configuration_not_approved"),
            ({"calibration_id": "synthetic-calibration-999"}, "calibration_not_approved"),
        ]
        for overrides, reason in cases:
            with self.subTest(reason=reason, overrides=overrides):
                result = evaluate_envelope(replace(self.t, **overrides))
                self.assertFalse(result.passed)
                self.assertIn(reason, result.reasons)

    def test_cross_field_mismatches_are_reported(self):
        result = evaluate_envelope(
            self.t,
            expected_batch_id="other-batch",
            expected_sample_count=999,
            expected_configuration_id="synthetic-config-OTHER",
            expected_calibration_id="synthetic-calibration-OTHER",
        )
        self.assertEqual(
            set(result.reasons),
            {
                "telemetry_batch_id_mismatch",
                "telemetry_sample_count_mismatch",
                "telemetry_configuration_mismatch",
                "telemetry_calibration_mismatch",
            },
        )

    def test_missing_telemetry_is_fail_closed_never_imputed(self):
        missing = replace(self.t, optical_power_dbm=None, temperature_c=None, detector_bias_v=None,
                          adc_clipping_count=None, calibration_age_s=None)
        result = evaluate_envelope(missing)
        self.assertFalse(result.passed)
        self.assertEqual(len(result.reasons), 5)
        self.assertTrue(all(r.endswith("_missing") for r in result.reasons))

    def test_policy_validation(self):
        base = dict(
            policy_id="p",
            optical_power_dbm_range=(-10.0, -2.0),
            temperature_c_range=(18.0, 30.0),
            detector_bias_v_range=(2.8, 3.4),
            max_adc_clipping_count=0,
            max_calibration_age_s=100,
            allowed_configuration_ids=frozenset({"c"}),
            allowed_calibration_ids=frozenset({"k"}),
        )
        self.assertEqual(EnvelopePolicy(**base).policy_id, "p")
        bad_variants = [
            {"policy_id": ""},
            {"optical_power_dbm_range": (-2.0, -10.0)},
            {"optical_power_dbm_range": (-10.0, -10.0)},
            {"temperature_c_range": (float("nan"), 30.0)},
            {"detector_bias_v_range": (2.8,)},
            {"max_adc_clipping_count": -1},
            {"max_calibration_age_s": True},
            {"allowed_configuration_ids": "synthetic-config-001"},
            {"allowed_calibration_ids": frozenset()},
            {"allowed_calibration_ids": frozenset({""})},
            {"allowed_configuration_ids": frozenset({1})},
        ]
        for overrides in bad_variants:
            with self.subTest(overrides=overrides):
                with self.assertRaises(EnvelopePolicyError):
                    EnvelopePolicy(**{**base, **overrides})

    def test_wrong_types_raise_type_error(self):
        with self.assertRaises(TypeError):
            evaluate_envelope("not telemetry")  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            evaluate_envelope(self.t, "not policy")  # type: ignore[arg-type]


class RctAptTests(unittest.TestCase):
    def test_demonstration_cutoffs_follow_the_documented_formulas(self):
        self.assertEqual(ASSUMED_H_BITS, 8.0)
        self.assertEqual(RCT_ALPHA, 2.0 ** -20)
        self.assertEqual(APT_ALPHA, 2.0 ** -20)
        self.assertEqual(DEFAULT_RCT_CUTOFF, 4)
        self.assertEqual(DEFAULT_APT_CUTOFF, 18)
        self.assertEqual(rct_cutoff(), 1 + math.ceil(20 / 8))
        self.assertEqual(APT_WINDOW, 1024)
        # Cutoff is the smallest C with P(Binomial(window, 2^-8) >= C) <= alpha.
        self.assertGreater(apt_cutoff(APT_WINDOW, APT_ALPHA, 8.0), 1)
        self.assertLessEqual(apt_cutoff(APT_WINDOW, 0.01, 8.0), APT_WINDOW)

    def test_cutoff_argument_validation(self):
        for bad_alpha in (0.0, 1.0, -0.5, True, 2.0, float("nan")):
            with self.subTest(bad_alpha=bad_alpha):
                with self.assertRaises(ValueError):
                    rct_cutoff(alpha=bad_alpha)  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    apt_cutoff(alpha=bad_alpha)  # type: ignore[arg-type]
        for bad_h in (0.0, -1.0, True):
            with self.assertRaises(ValueError):
                rct_cutoff(assumed_h_bits=bad_h)  # type: ignore[arg-type]
            with self.assertRaises(ValueError):
                apt_cutoff(assumed_h_bits=bad_h)  # type: ignore[arg-type]
        for bad_window in (0, -10, True, 1.5):
            with self.assertRaises(ValueError):
                apt_cutoff(window=bad_window)  # type: ignore[arg-type]

    def test_rct_max_run(self):
        self.assertEqual(rct_max_run(b""), 0)
        self.assertEqual(rct_max_run(b"abc"), 1)
        self.assertEqual(rct_max_run(b"abbbc"), 3)
        self.assertEqual(rct_max_run(bytes([0]) * 9), 9)
        self.assertEqual(rct_max_run(bytes([0, 1, 1, 0, 0, 0, 2])), 3)
        self.assertEqual(rct_max_run(bytearray(b"aaab")), 3)

    def test_apt_max_count(self):
        w = 8
        # Every window starts with 0x01 and at least 5 entries are 0x01 -> max count 5.
        payload = bytes([1, 1, 1, 1, 1, 2, 3, 4, 1])
        self.assertEqual(apt_max_count(payload, w), 5)
        self.assertEqual(apt_max_count(bytes(range(w)), w), 1)
        self.assertEqual(apt_max_count(bytes([9] * 10), w), w)
        with self.assertRaises(ValueError):
            apt_max_count(b"\x00" * 7, w)
        for bad_window in (0, -1, True):
            with self.assertRaises(ValueError):
                apt_max_count(b"\x00" * 8, bad_window)  # type: ignore[arg-type]

    def test_uniform_random_bytes_stay_below_demo_cutoffs(self):
        payload = SyntheticSource(seed=999).acquire("job-apt", 4096).payload
        self.assertLess(rct_max_run(payload), DEFAULT_RCT_CUTOFF)
        self.assertLess(apt_max_count(payload), DEFAULT_APT_CUTOFF)


class HealthPolicyTests(unittest.TestCase):
    def setUp(self):
        self.batch = SyntheticSource(seed=99).acquire("job-health", 2048)
        self.t = _telemetry(self.batch)

    def _assess(self, payload=None, telemetry=None, **overrides):
        return assess_health(
            self.batch.payload if payload is None else payload,
            self.t if telemetry is None else telemetry,
            expected_batch_id=overrides.pop("expected_batch_id", self.batch.batch_id),
            **overrides,
        )

    def test_nominal_batch_passes_and_report_is_consistent(self):
        report = self._assess(
            expected_configuration_id="synthetic-config-001",
            expected_calibration_id="synthetic-calibration-001",
        )
        self.assertTrue(report.passed, report.reasons)
        self.assertTrue(report.batch_passed and report.rct_passed and report.apt_passed and report.envelope_passed)
        self.assertEqual(report.policy_id, HEALTH_POLICY_ID)
        self.assertEqual(report.reasons, ())
        self.assertEqual(report.sample_count, 2048)
        self.assertEqual(report.rct_cutoff, DEFAULT_RCT_CUTOFF)
        self.assertEqual(report.apt_window, APT_WINDOW)
        self.assertEqual(report.apt_cutoff, DEFAULT_APT_CUTOFF)
        self.assertEqual(report.telemetry_digest, telemetry_digest(self.t))
        self.assertEqual(report.clock_status, "OK")
        self.assertEqual(report.pulse_status, "OK")
        self.assertEqual(report.calibration_age_s, 60)

    def test_report_digest_is_deterministic_and_binds_all_fields(self):
        report = self._assess()
        digest = health_report_digest(report)
        self.assertEqual(len(digest), 32)
        self.assertEqual(digest, health_report_digest(self._assess()))
        self.assertNotEqual(digest, health_report_digest(report, "other-policy"))
        for name, value in (
            ("passed", False),
            ("sample_count", 1),
            ("unique_count", 1),
            ("saturation_count", 1),
            ("repeated_adjacent_count", 1),
            ("rct_max_run", 1),
            ("apt_max_count", 1),
            ("rct_cutoff", 5),
            ("apt_cutoff", 19),
            ("apt_window", 512),
            ("envelope_passed", False),
            ("batch_passed", False),
            ("rct_passed", False),
            ("apt_passed", False),
            ("telemetry_digest", hashlib.sha256(b"other").digest()),
            ("calibration_age_s", 61),
            ("calibration_age_s", None),
            ("clock_status", "UNKNOWN"),
        ):
            if name == "passed":
                continue  # passed=False with no reasons is rejected by the dataclass
            with self.subTest(field=name):
                self.assertNotEqual(digest, health_report_digest(replace(report, **{name: value})))
        # Reasons participate via the body.
        failed = replace(report, passed=False, reasons=("rct_failed",))
        self.assertEqual(failed.passed, (len(failed.reasons) == 0))
        self.assertNotEqual(digest, health_report_digest(failed))

    def test_report_body_is_restricted_cbor_and_has_no_floats(self):
        body = health_report_body(self._assess())
        decoded = cbor2.loads(cbor2.dumps(body, canonical=True))
        self.assertEqual(decoded, body)

        def check(value, path="body"):
            if isinstance(value, float):
                self.fail(f"float at {path}")
            if isinstance(value, dict):
                for key, item in value.items():
                    self.assertIsInstance(key, str)
                    check(item, f"{path}.{key}")
            elif isinstance(value, (list, tuple)):
                for index, item in enumerate(value):
                    check(item, f"{path}[{index}]")

        check(body)
        self.assertIsInstance(body["telemetry_digest"], bytes)

    def test_stuck_run_at_cutoff_fails_rct(self):
        payload = bytearray(self.batch.payload)
        payload[100:100 + DEFAULT_RCT_CUTOFF] = bytes([0x5A]) * DEFAULT_RCT_CUTOFF
        report = self._assess(payload=bytes(payload))
        self.assertFalse(report.passed)
        self.assertFalse(report.rct_passed)
        self.assertIn("rct_failed", report.reasons)
        self.assertGreaterEqual(report.rct_max_run, DEFAULT_RCT_CUTOFF)
        # One byte shorter than the cutoff does not trigger the RCT failure.
        shorter = bytearray(self.batch.payload)
        shorter[100:100 + DEFAULT_RCT_CUTOFF - 1] = bytes([0x5A]) * (DEFAULT_RCT_CUTOFF - 1)
        report_ok = self._assess(payload=bytes(shorter))
        self.assertTrue(report_ok.rct_passed, report_ok.reasons)

    def test_dominant_value_at_apt_cutoff_fails_apt(self):
        payload = bytearray(self.batch.payload)
        for position in range(0, APT_WINDOW, max(1, APT_WINDOW // DEFAULT_APT_CUTOFF)):
            payload[position] = 0x77
        report = self._assess(payload=bytes(payload))
        self.assertFalse(report.passed)
        self.assertFalse(report.apt_passed)
        self.assertIn("apt_failed", report.reasons)
        self.assertGreaterEqual(report.apt_max_count, DEFAULT_APT_CUTOFF)

    def test_short_payload_fails_closed_for_apt_and_empty_fails_rct(self):
        short = self.batch.payload[:100]
        t = replace(self.t, sample_count=100)
        report = assess_health(short, t, expected_batch_id=self.batch.batch_id)
        self.assertFalse(report.passed)
        self.assertFalse(report.apt_passed)
        self.assertTrue(report.rct_passed)  # 100 >= RCT cutoff; the 4-byte minimum is satisfied
        self.assertIn("apt_insufficient_samples", report.reasons)
        self.assertEqual(report.apt_max_count, 0)
        self.assertEqual(report.apt_window, APT_WINDOW)
        # Payloads shorter than the RCT cutoff can never demonstrate a run, so they
        # are untestable and fail closed rather than passing trivially.
        tiny = self.batch.payload[:3]
        tiny_report = assess_health(tiny, replace(self.t, sample_count=3), expected_batch_id=self.batch.batch_id)
        self.assertFalse(tiny_report.passed)
        self.assertFalse(tiny_report.rct_passed)
        self.assertIn("rct_insufficient_samples", tiny_report.reasons)
        self.assertIn("apt_insufficient_samples", tiny_report.reasons)
        self.assertEqual(tiny_report.rct_max_run, 1)
        empty = assess_health(b"", replace(self.t, sample_count=0), expected_batch_id=self.batch.batch_id)
        self.assertFalse(empty.passed)
        self.assertIn("empty_batch", empty.reasons)
        self.assertIn("rct_insufficient_samples", empty.reasons)
        self.assertIn("apt_insufficient_samples", empty.reasons)
        self.assertEqual(empty.sample_count, 0)

    def test_reasons_aggregate_from_batch_rct_apt_and_envelope(self):
        payload = bytes([0x00]) * 2048
        report = self._assess(payload=payload, telemetry=replace(self.t, temperature_c=99.0))
        self.assertFalse(report.passed)
        for reason in (
            "low_byte_diversity_demo_check",
            "high_extreme_byte_fraction_demo_check",
            "high_adjacent_repeat_fraction_demo_check",
            "rct_failed",
            "apt_failed",
            "temperature_c_out_of_range",
        ):
            with self.subTest(reason=reason):
                self.assertIn(reason, report.reasons)
        self.assertTrue(report.batch_passed is False and report.rct_passed is False and report.apt_passed is False)
        self.assertFalse(report.envelope_passed)

    def test_envelope_failure_alone_fails_health(self):
        report = self._assess(telemetry=replace(self.t, clock_status="LOST"))
        self.assertFalse(report.passed)
        self.assertEqual(report.reasons, ("clock_not_ok",))
        self.assertTrue(report.batch_passed and report.rct_passed and report.apt_passed)
        self.assertFalse(report.envelope_passed)

    def test_cross_checks_with_expected_identifiers(self):
        report = self._assess(
            expected_batch_id="other-batch",
            expected_configuration_id="other-config",
            expected_calibration_id="other-calibration",
        )
        self.assertEqual(
            set(report.reasons),
            {
                "telemetry_batch_id_mismatch",
                "telemetry_configuration_mismatch",
                "telemetry_calibration_mismatch",
            },
        )

    def test_argument_validation(self):
        with self.assertRaises(TypeError):
            assess_health("not bytes", self.t, expected_batch_id=self.batch.batch_id)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            assess_health(self.batch.payload, "not telemetry", expected_batch_id=self.batch.batch_id)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            assess_health(self.batch.payload, self.t, expected_batch_id=self.batch.batch_id, policy="p")  # type: ignore[arg-type]
        for keyword in ("expected_batch_id", "health_policy_id"):
            kwargs = {"expected_batch_id": self.batch.batch_id}
            kwargs[keyword] = ""
            with self.subTest(keyword=keyword):
                with self.assertRaises(ValueError):
                    assess_health(self.batch.payload, self.t, **kwargs)
        for keyword in ("rct_cutoff_value", "apt_window", "apt_cutoff_value"):
            for bad in (0, -1, True):
                with self.subTest(keyword=keyword, bad=bad):
                    with self.assertRaises(ValueError):
                        assess_health(self.batch.payload, self.t, expected_batch_id=self.batch.batch_id, **{keyword: bad})

    def test_dataclass_enforces_invariants(self):
        report = self._assess()
        with self.assertRaises(ValueError):
            replace(report, passed=False)
        with self.assertRaises(ValueError):
            replace(report, passed=True, reasons=("x",))
        with self.assertRaises(ValueError):
            replace(report, telemetry_digest=b"short")
        with self.assertRaises(ValueError):
            replace(report, sample_count=-1)
        with self.assertRaises(ValueError):
            replace(report, clock_status="MAYBE")
        with self.assertRaises(ValueError):
            replace(report, reasons=["rct_failed"])  # list, not tuple
        with self.assertRaises(ValueError):
            replace(report, calibration_age_s=-1)


class SyntheticFaultTests(unittest.TestCase):
    def test_every_variant_is_deterministic_and_detected_as_declared(self):
        self.assertEqual(FAULT_CLASSES, ("E0", "E2", "E3", "E4", "E5", "E6"))
        for fault_id in FAULT_CLASSES:
            for index, variant in enumerate(FAULT_VARIANTS[fault_id]):
                with self.subTest(fault=fault_id, variant=variant):
                    case = generate_case(20261231, index, fault_id, variant)
                    again = generate_case(20261231, index, fault_id, variant)
                    self.assertEqual(case, again)
                    self.assertIn(case.execution_label, ("SYNTHETIC", "SIMULATED"))
                    self.assertEqual(case.batch.job_id, f"job-{fault_id}-{index:06d}")
                    self.assertTrue(case.telemetry.batch_id == case.batch.batch_id)
                    if fault_id == "E0":
                        self.assertFalse(case.expected_detection)
                        self.assertIsNone(case.expected_reason)
                        self.assertEqual(case.execution_label, "SYNTHETIC")
                    else:
                        self.assertTrue(case.expected_detection)
                        self.assertIsNotNone(case.expected_reason)
                    report = assess_health(
                        case.batch.payload, case.telemetry, expected_batch_id=case.batch.batch_id
                    )
                    self.assertEqual(report.passed, not case.expected_detection, report.reasons)
                    if case.expected_reason is not None:
                        self.assertIn(case.expected_reason, report.reasons)

    def test_generate_cases_cycles_variants(self):
        cases = generate_cases("E4", 5, seed=11)
        self.assertEqual([c.variant for c in cases], ["stuck_run", "repeated_pattern", "stuck_run", "repeated_pattern", "stuck_run"])
        self.assertEqual([c.variant for c in generate_cases("E4", 1, seed=11)], ["stuck_run"])
        self.assertEqual(len({c.batch.payload for c in cases}), len(cases))

    def test_generation_argument_validation(self):
        with self.assertRaises(ValueError):
            generate_case(1, 0, "E1")
        with self.assertRaises(ValueError):
            generate_case(1, 0, "E7")
        with self.assertRaises(ValueError):
            generate_case(1, -1, "E0")
        with self.assertRaises(ValueError):
            generate_case(1, True, "E0")
        with self.assertRaises(ValueError):
            generate_case(1, 0, "E2", "not-a-variant")
        for bad_n in (0, -1, True):
            with self.assertRaises(ValueError):
                generate_cases("E0", bad_n)  # type: ignore[arg-type]

    def test_normal_telemetry_is_in_range_and_seed_deterministic(self):
        batch = SyntheticSource(seed=5).acquire("job-t", 2048)
        first = normal_telemetry(batch, rng=random.Random("same"), session_id="syn-session-x")
        second = normal_telemetry(batch, rng=random.Random("same"), session_id="syn-session-x")
        self.assertEqual(first, second)
        self.assertTrue(evaluate_envelope(first, expected_batch_id=batch.batch_id).passed)
        self.assertEqual(first.sample_count, 2048)
        self.assertEqual(first.configuration_id, "synthetic-config-001")
        self.assertEqual(first.calibration_id, "synthetic-calibration-001")

    def test_fault_labels_are_honest_about_simulation(self):
        self.assertEqual(generate_case(1, 0, "E4", "stuck_run").execution_label, "SYNTHETIC")
        self.assertEqual(generate_case(1, 0, "E2", "attenuation").execution_label, "SIMULATED")
        self.assertEqual(generate_case(1, 0, "E2", "missing_optical_power").execution_label, "SYNTHETIC")
        self.assertEqual(generate_case(1, 0, "E3").execution_label, "SIMULATED")
        self.assertEqual(generate_case(1, 0, "E5", "clock_lost").execution_label, "SIMULATED")
        self.assertEqual(generate_case(1, 0, "E6", "stale_calibration").execution_label, "SYNTHETIC")


if __name__ == "__main__":
    unittest.main()
