"""Tests for evidence protocol v0.3: canonical CBOR, schema validation, Ed25519."""
from __future__ import annotations

import hashlib
import json
import random
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cbor2

from pea.faults import normal_telemetry
from pea.health_policy import assess_health
from pea.keys import (
    KeyFormatError,
    Signer,
    Verifier,
    key_id_from_public_bytes,
)
from pea.protocol import (
    HEALTH_POLICY_ID,
    SCHEMA_VERSION,
    ProtocolError,
    EvidenceContext,
    build_evidence_record,
    canonical_record_bytes,
    decode_canonical_record_bytes,
    evidence_from_map,
    evidence_to_map,
    health_report_digest,
    make_health_summary,
    sign_record,
    signing_message,
    verify_record,
)
from pea.source import SyntheticSource

TEST_PRIVATE_KEY = bytes(range(32))  # deterministic TEST-ONLY key, never use in production


class KeyTests(unittest.TestCase):
    def test_key_id_is_stable_and_derived_from_public_key(self):
        signer = Signer.from_private_bytes(TEST_PRIVATE_KEY)
        raw_public = signer.verifier().public_key_bytes()
        self.assertEqual(len(raw_public), 32)
        self.assertEqual(signer.key_id, key_id_from_public_bytes(raw_public))
        self.assertEqual(len(signer.key_id), 16)
        other = Signer.generate()
        self.assertNotEqual(signer.key_id, other.key_id)
        self.assertEqual(Verifier.from_public_bytes(raw_public).key_id, signer.key_id)

    def test_pem_roundtrip_with_and_without_password(self):
        signer = Signer.generate()
        self.assertEqual(Signer.from_pem(signer.to_pem()).key_id, signer.key_id)
        encrypted = signer.to_pem(password=b"correct horse battery staple")
        self.assertEqual(Signer.from_pem(encrypted, b"correct horse battery staple").key_id, signer.key_id)
        with self.assertRaises(KeyFormatError):
            Signer.from_pem(encrypted, b"wrong password")
        verifier = signer.verifier()
        self.assertEqual(Verifier.from_pem(verifier.to_pem()).key_id, verifier.key_id)

    def test_malformed_keys_raise_key_format_error(self):
        for bad in (b"", b"short", b"x" * 31, b"x" * 33, None, "a" * 32):
            with self.subTest(bad=type(bad).__name__):
                with self.assertRaises(KeyFormatError):
                    Verifier.from_public_bytes(bad)  # type: ignore[arg-type]
                with self.assertRaises(KeyFormatError):
                    Signer.from_private_bytes(bad)  # type: ignore[arg-type]
        with self.assertRaises(KeyFormatError):
            Signer.from_pem(b"not a pem")
        with self.assertRaises(KeyFormatError):
            Verifier.from_pem(b"not a pem")

    def test_verifier_never_raises_on_bad_signature_inputs(self):
        signer = Signer.generate()
        verifier = signer.verifier()
        message = b"message"
        good = signer.sign(message)
        self.assertTrue(verifier.verify(message, good))
        for bad in (None, b"", good[:-1], good + b"\x00", "a" * 64, 123, object()):
            with self.subTest(bad=type(bad).__name__):
                self.assertFalse(verifier.verify(message, bad))  # type: ignore[arg-type]
        self.assertFalse(verifier.verify(None, good))  # type: ignore[arg-type]
        self.assertTrue(verifier.verify(message, bytearray(good)))  # bytes-like signature accepted


def _health(batch, *, tag: str = "protocol-unit-test"):
    """Synthetic health assessment with in-range synthetic telemetry."""
    telemetry = normal_telemetry(
        batch,
        rng=random.Random(f"pea-test:{tag}:{batch.batch_id}"),
        session_id=f"syn-session-{tag}",
    )
    return (
        assess_health(batch.payload, telemetry, expected_batch_id=batch.batch_id),
        telemetry,
    )


class ProtocolRecordTests(unittest.TestCase):
    def setUp(self):
        self.signer = Signer.from_private_bytes(TEST_PRIVATE_KEY)
        self.verifier = self.signer.verifier()
        self.source = SyntheticSource(seed=12345)
        self.batch = self.source.acquire("job-A", 2048)
        self.health, self.telemetry = _health(self.batch)
        self.context = EvidenceContext(
            source_id="SYNTHETIC_TEST_SOURCE",
            acquisition_id="acq-001",
            configuration_id="cfg-001",
            calibration_id="cal-001",
            controller_id="gate-unit-test",
            firmware_digest=hashlib.sha256(b"unit-test-firmware-v0.3").digest(),
            policy_version="demo-v1",
        )
        self.record = build_evidence_record(
            self.batch, self.health, counter=1, context=self.context, key_id=self.signer.key_id
        )
        self.signature = sign_record(self.record, self.signer)

    def test_record_fields_bind_exact_batch_and_health(self):
        record = self.record
        self.assertEqual(record.schema_version, SCHEMA_VERSION)
        self.assertEqual(record.payload_digest, hashlib.sha256(self.batch.payload).digest())
        self.assertEqual(record.sample_count, len(self.batch.payload))
        self.assertEqual(record.health.report_digest, health_report_digest(self.health, HEALTH_POLICY_ID))
        self.assertTrue(record.health.passed)
        self.assertEqual(len(record.evidence_id), 16)
        self.assertIsNone(record.timestamp)

    def test_record_construction_is_deterministic(self):
        again = build_evidence_record(
            self.batch, self.health, counter=1, context=self.context, key_id=self.signer.key_id
        )
        self.assertEqual(again, self.record)
        self.assertEqual(canonical_record_bytes(again), canonical_record_bytes(self.record))

    def test_evidence_id_changes_when_any_bound_field_changes(self):
        other_context = replace(self.context, configuration_id="cfg-002")
        changed = build_evidence_record(
            self.batch, self.health, counter=1, context=other_context, key_id=self.signer.key_id
        )
        self.assertNotEqual(changed.evidence_id, self.record.evidence_id)
        other_batch = self.source.acquire("job-A", 2048)
        other_health, _ = _health(other_batch, tag="other")
        changed_batch = build_evidence_record(
            other_batch, other_health, counter=1, context=self.context, key_id=self.signer.key_id
        )
        self.assertNotEqual(changed_batch.evidence_id, self.record.evidence_id)
        changed_counter = build_evidence_record(
            self.batch, self.health, counter=2, context=self.context, key_id=self.signer.key_id
        )
        self.assertNotEqual(changed_counter.evidence_id, self.record.evidence_id)

    def test_canonical_cbor_roundtrip_and_noncanonical_rejection(self):
        encoded = canonical_record_bytes(self.record)
        self.assertIsInstance(encoded, bytes)
        self.assertEqual(decode_canonical_record_bytes(encoded), self.record)
        self.assertEqual(canonical_record_bytes(decode_canonical_record_bytes(encoded)), encoded)

        noncanonical = cbor2.dumps(evidence_to_map(self.record), canonical=False)
        if noncanonical != encoded:
            with self.assertRaises(ProtocolError):
                decode_canonical_record_bytes(noncanonical)
        with self.assertRaises(ProtocolError):
            decode_canonical_record_bytes(encoded + b"\x00")
        with self.assertRaises(ProtocolError):
            decode_canonical_record_bytes(b"\xff\xff")
        with self.assertRaises(ProtocolError):
            decode_canonical_record_bytes("not bytes")  # type: ignore[arg-type]

    def test_health_summary_digest_binds_counts_reasons_and_policy(self):
        base = health_report_digest(self.health)
        self.assertEqual(len(base), 32)
        self.assertNotEqual(base, health_report_digest(self.health, "other-policy"))
        # Same telemetry claims 2048 samples but the payload is 512 saturated zero bytes.
        unhealthy = assess_health(bytes(512), self.telemetry, expected_batch_id=self.batch.batch_id)
        self.assertFalse(unhealthy.passed)
        self.assertNotEqual(base, health_report_digest(unhealthy))
        summary = make_health_summary(self.health)
        self.assertTrue(summary.passed)
        self.assertEqual(summary.policy_id, HEALTH_POLICY_ID)
        with self.assertRaises(ProtocolError):
            make_health_summary(self.health, "")
        with self.assertRaises(ProtocolError):
            build_evidence_record(self.batch, "not a health report", 1, self.context, self.signer.key_id)  # type: ignore[arg-type]

    def test_builder_rejects_bad_inputs(self):
        with self.assertRaises(ProtocolError):
            build_evidence_record(self.batch, self.health, 0, self.context, self.signer.key_id)
        with self.assertRaises(ProtocolError):
            build_evidence_record(self.batch, self.health, True, self.context, self.signer.key_id)  # type: ignore[arg-type]
        with self.assertRaises(ProtocolError):
            build_evidence_record(self.batch, self.health, 1, self.context, "NOT-A-KEY-ID")
        with self.assertRaises(ProtocolError):
            build_evidence_record(self.batch, self.health, 1, "not-context", self.signer.key_id)  # type: ignore[arg-type]
        with self.assertRaises(ProtocolError):
            EvidenceContext("src", "acq", "cfg", "cal", "ctl", b"short", "demo-v1")

    def test_signature_verifies_and_detects_tampering(self):
        self.assertTrue(verify_record(self.record, self.signature, self.verifier))
        self.assertEqual(len(self.signature), 64)
        self.assertEqual(self.signature, sign_record(self.record, self.signer))
        tampered = replace(self.record, job_id="job-B")
        self.assertFalse(verify_record(tampered, self.signature, self.verifier))
        tampered_health = replace(self.record, health=replace(self.record.health, passed=False))
        self.assertFalse(verify_record(tampered_health, self.signature, self.verifier))
        wrong_verifier = Signer.generate().verifier()
        self.assertFalse(verify_record(self.record, self.signature, wrong_verifier))
        with self.assertRaises(ProtocolError):
            sign_record(self.record, Signer.generate())

    def test_signature_verification_never_raises_on_malformed_input(self):
        for bad_sig in (None, b"", b"\x00" * 63, b"\x00" * 65, "0" * 128, 123, object()):
            with self.subTest(sig=type(bad_sig).__name__):
                self.assertFalse(verify_record(self.record, bad_sig, self.verifier))  # type: ignore[arg-type]
        self.assertFalse(verify_record(None, self.signature, self.verifier))  # type: ignore[arg-type]
        self.assertFalse(verify_record(self.record, self.signature, None))  # type: ignore[arg-type]
        self.assertFalse(verify_record("not a record", self.signature, self.verifier))  # type: ignore[arg-type]

    def test_evidence_from_map_rejects_structural_problems(self):
        valid = evidence_to_map(self.record)
        self.assertEqual(evidence_from_map(valid), self.record)

        missing = dict(valid)
        missing.pop("job_id")
        with self.assertRaises(ProtocolError):
            evidence_from_map(missing)

        extra = dict(valid, extra_field=1)
        with self.assertRaises(ProtocolError):
            evidence_from_map(extra)

        wrong_type = dict(valid, counter="1")
        with self.assertRaises(ProtocolError):
            evidence_from_map(wrong_type)

        bad_bool = dict(valid, counter=True)
        with self.assertRaises(ProtocolError):
            evidence_from_map(bad_bool)

        bad_id = dict(valid, evidence_id=b"\x00" * 16)
        with self.assertRaises(ProtocolError):
            evidence_from_map(bad_id)

        bad_health = dict(valid, health={"passed": True, "policy_id": HEALTH_POLICY_ID})
        with self.assertRaises(ProtocolError):
            evidence_from_map(bad_health)

        bad_health_types = dict(valid, health=dict(valid["health"], passed=1))
        with self.assertRaises(ProtocolError):
            evidence_from_map(bad_health_types)

        with self.assertRaises(ProtocolError):
            evidence_from_map(None)
        with self.assertRaises(ProtocolError):
            evidence_from_map([])

    def test_signing_message_has_domain_separation(self):
        message = signing_message(self.record)
        self.assertTrue(message.startswith(b"pea-evidence-v0.3\x00"))
        self.assertEqual(len(message), len(b"pea-evidence-v0.3\x00") + 32)


class FrozenVectorTests(unittest.TestCase):
    """Reproduce the frozen protocol v0.3 vector from tests/vectors/."""

    @classmethod
    def setUpClass(cls):
        vector_path = Path(__file__).resolve().parent / "vectors" / "evidence_v0_3_vector.json"
        cls.vector = json.loads(vector_path.read_text(encoding="utf-8"))

    def test_frozen_vector_reproduces_byte_for_byte(self):
        from pea.telemetry import TelemetryVector

        v = self.vector
        e = v["expected"]
        signer = Signer.from_private_bytes(bytes.fromhex(v["private_key_hex"]))
        self.assertEqual(signer.key_id, e["key_id"])
        source = SyntheticSource(seed=v["source"]["seed"])
        batch = source.acquire(v["source"]["job_id"], v["source"]["payload_len"])
        self.assertEqual(batch.batch_id, e["batch_id"])
        self.assertEqual(hashlib.sha256(batch.payload).hexdigest(), e["payload_sha256_hex"])

        t = v["telemetry"]
        telemetry = TelemetryVector(
            session_id=t["session_id"],
            batch_id=batch.batch_id,
            sample_count=t["sample_count"],
            optical_power_dbm=t["optical_power_dbm"],
            temperature_c=t["temperature_c"],
            detector_bias_v=t["detector_bias_v"],
            adc_clipping_count=t["adc_clipping_count"],
            clock_status=t["clock_status"],
            pulse_status=t["pulse_status"],
            configuration_id=t["configuration_id"],
            calibration_id=t["calibration_id"],
            calibration_age_s=t["calibration_age_s"],
        )
        report = assess_health(
            batch.payload,
            telemetry,
            expected_batch_id=batch.batch_id,
            expected_configuration_id=v["context"]["configuration_id"],
            expected_calibration_id=v["context"]["calibration_id"],
        )
        self.assertEqual(report.passed, e["health_passed"])
        self.assertTrue(report.passed, report.reasons)
        self.assertEqual(list(report.reasons), e["health_reasons"])
        self.assertEqual(report.rct_cutoff, e["rct_cutoff"])
        self.assertEqual(report.rct_max_run, e["rct_max_run"])
        self.assertEqual(report.apt_window, e["apt_window"])
        self.assertEqual(report.apt_cutoff, e["apt_cutoff"])
        self.assertEqual(report.apt_max_count, e["apt_max_count"])
        self.assertEqual(report.telemetry_digest.hex(), e["telemetry_digest_hex"])
        self.assertEqual(health_report_digest(report).hex(), e["health_report_digest_hex"])
        self.assertEqual(
            {
                "sample_count": report.sample_count,
                "unique_count": report.unique_count,
                "saturation_count": report.saturation_count,
                "repeated_adjacent_count": report.repeated_adjacent_count,
            },
            e["health_counts"],
        )

        c = v["context"]
        context = EvidenceContext(
            source_id=c["source_id"],
            acquisition_id=c["acquisition_id"],
            configuration_id=c["configuration_id"],
            calibration_id=c["calibration_id"],
            controller_id=c["controller_id"],
            firmware_digest=bytes.fromhex(c["firmware_digest_hex"]),
            policy_version=c["policy_version"],
        )
        record = build_evidence_record(
            batch, report, v["counter"], context, signer.key_id, timestamp=v["timestamp"]
        )
        self.assertEqual(record.evidence_id.hex(), e["evidence_id_hex"])
        encoded = canonical_record_bytes(record)
        self.assertEqual(encoded.hex(), e["canonical_cbor_hex"])
        self.assertEqual(signing_message(record).hex(), e["signing_message_hex"])
        signature = sign_record(record, signer)
        self.assertEqual(signature.hex(), e["signature_hex"])

        decoded = decode_canonical_record_bytes(encoded)
        self.assertEqual(decoded, record)
        self.assertTrue(verify_record(decoded, bytes.fromhex(e["signature_hex"]), signer.verifier()))

if __name__ == "__main__":
    unittest.main()
