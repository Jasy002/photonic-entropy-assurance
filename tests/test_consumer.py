"""Tests for verified workflow consumers (mock and optional Qiskit simulator)."""
from __future__ import annotations

import hashlib
import importlib.util
import random
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pea.audit import AuditLogger
from pea.consumer import MockVerifiedConsumer, QiskitWorkflowConsumer, VerifiedWorkflowConsumer
from pea.gate import ApprovedRelease, ReleaseGate
from pea.faults import normal_telemetry
from pea.health_policy import assess_health
from pea.keys import Signer
from pea.ledger import FreshnessLedger
from pea.protocol import EvidenceContext, build_evidence_record, sign_record
from pea.source import SyntheticSource

POLICY = "demo-v1"
HAS_QISKIT = importlib.util.find_spec("qiskit") is not None


def _make_release(tmp: Path, job_id: str = "job-A"):
    signer = Signer.generate()
    source = SyntheticSource(seed=777)
    batch = source.acquire(job_id, 2048)
    telemetry = normal_telemetry(
        batch, rng=random.Random(f"pea-consumer-test:{job_id}"), session_id="syn-session-consumer"
    )
    health = assess_health(batch.payload, telemetry, expected_batch_id=batch.batch_id)
    context = EvidenceContext(
        source_id="SYNTHETIC_TEST_SOURCE",
        acquisition_id="acq-001",
        configuration_id="cfg-001",
        calibration_id="cal-001",
        controller_id="consumer-unit-test",
        firmware_digest=hashlib.sha256(b"consumer-test-firmware-v0.3").digest(),
        policy_version=POLICY,
    )
    record = build_evidence_record(batch, health, 1, context, signer.key_id)
    signature = sign_record(record, signer)
    gate = ReleaseGate(
        signer.verifier(),
        FreshnessLedger(tmp / "ledger.json"),
        approved_policy_version=POLICY,
        audit_logger=AuditLogger(tmp / "audit.jsonl"),
    )
    assert gate.self_check()
    decision = gate.authorize(batch, health, record, signature, job_id)
    assert decision.accepted, decision.reasons
    return signer, decision.release


class VerifiedConsumerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.signer, self.release = _make_release(self.tmp)
        self.consumer = MockVerifiedConsumer(self.signer.verifier(), POLICY)

    def test_valid_release_is_consumed(self):
        result = self.consumer.submit(self.release, expected_job_id="job-A")
        self.assertEqual(result["status"], "SUBMITTED")
        self.assertEqual(result["consumer"], "MOCK_VERIFIED_WORKFLOW")
        self.assertEqual(result["job_id"], "job-A")
        self.assertEqual(result["evidence_id"], self.release.evidence.evidence_id.hex())
        self.assertEqual(result["received_bytes"], 2048)
        self.assertEqual(result["counter"], 1)

    def test_non_release_objects_are_rejected(self):
        for bad in (None, {"payload": b"x"}, self.release.payload, self.release.evidence, "release"):
            with self.subTest(bad=type(bad).__name__):
                result = self.consumer.submit(bad)  # type: ignore[arg-type]
                self.assertEqual(result["status"], "REJECTED")
                self.assertEqual(result["reasons"], ["invalid_release_object"])

    def test_tampered_release_payload_is_rejected(self):
        tampered_payload = self.release.payload[:-1] + bytes([self.release.payload[-1] ^ 1])
        result = self.consumer.submit(replace(self.release, payload=tampered_payload), expected_job_id="job-A")
        self.assertEqual(result["status"], "REJECTED")
        self.assertIn("payload_digest_mismatch", result["reasons"])

    def test_tampered_release_evidence_is_rejected(self):
        tampered_evidence = replace(self.release.evidence, batch_id="other-batch")
        result = self.consumer.submit(replace(self.release, evidence=tampered_evidence), expected_job_id="job-A")
        self.assertEqual(result["status"], "REJECTED")
        self.assertIn("invalid_evidence_authentication", result["reasons"])

    def test_tampered_release_signature_is_rejected(self):
        bad_signature = bytes([self.release.signature[0] ^ 1]) + self.release.signature[1:]
        result = self.consumer.submit(replace(self.release, signature=bad_signature), expected_job_id="job-A")
        self.assertEqual(result["status"], "REJECTED")
        self.assertIn("invalid_evidence_authentication", result["reasons"])

    def test_untrusted_verifier_rejects_release(self):
        other_consumer = MockVerifiedConsumer(Signer.generate().verifier(), POLICY)
        result = other_consumer.submit(self.release, expected_job_id="job-A")
        self.assertEqual(result["status"], "REJECTED")
        self.assertIn("invalid_evidence_authentication", result["reasons"])

    def test_job_and_policy_mismatch_are_rejected(self):
        wrong_job = self.consumer.submit(self.release, expected_job_id="job-B")
        self.assertEqual(wrong_job["status"], "REJECTED")
        self.assertEqual(wrong_job["reasons"], ["job_id_mismatch"])

        wrong_policy = MockVerifiedConsumer(self.signer.verifier(), "other-policy")
        denied = wrong_policy.submit(self.release, expected_job_id="job-A")
        self.assertEqual(denied["status"], "REJECTED")
        self.assertEqual(denied["reasons"], ["policy_version_mismatch"])

        wrong_health_policy = MockVerifiedConsumer(
            self.signer.verifier(), POLICY, approved_health_policy_id="other-health-policy"
        )
        denied_health = wrong_health_policy.submit(self.release, expected_job_id="job-A")
        self.assertEqual(denied_health["status"], "REJECTED")
        self.assertEqual(denied_health["reasons"], ["health_policy_mismatch"])

    def test_release_object_enforces_invariants(self):
        with self.assertRaises(TypeError):
            replace(self.release, payload=bytearray(self.release.payload))
        with self.assertRaises(ValueError):
            replace(self.release, signature=b"short")
        with self.assertRaises(ValueError):
            replace(self.release, gate_id="")
        with self.assertRaises(TypeError):
            ApprovedRelease(self.release.payload, "not-evidence", self.release.signature, "gate")  # type: ignore[arg-type]

    def test_verified_workflow_consumer_is_abstract(self):
        base = VerifiedWorkflowConsumer(self.signer.verifier(), POLICY)
        ok, reasons = base.verify_release(self.release, "job-A")
        self.assertTrue(ok, reasons)
        with self.assertRaises(NotImplementedError):
            base.submit(self.release, expected_job_id="job-A")


@unittest.skipUnless(HAS_QISKIT, "Qiskit optional extra not installed")
class QiskitConsumerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.signer, self.release = _make_release(self.tmp)

    def test_qiskit_consumer_returns_deterministic_simulation_counts(self):
        consumer = QiskitWorkflowConsumer(self.signer.verifier(), POLICY, shots=256)
        first = consumer.submit(self.release, expected_job_id="job-A")
        second = consumer.submit(self.release, expected_job_id="job-A")
        self.assertEqual(first["status"], "SIMULATED")
        self.assertEqual(first["consumer"], "QISKIT_STATEVECTOR_SIMULATOR")
        self.assertEqual(first["job_id"], "job-A")
        self.assertEqual(first["shots"], 256)
        self.assertEqual(sum(first["counts"].values()), 256)
        self.assertTrue(all(set(key) <= {"0", "1"} and len(key) == 3 for key in first["counts"]))
        self.assertEqual(first["counts"], second["counts"])
        self.assertIn("not evidence of quantum entropy", first["note"])
        self.assertEqual(first["evidence_id"], self.release.evidence.evidence_id.hex())

    def test_qiskit_consumer_rejects_tampered_or_misbound_release(self):
        consumer = QiskitWorkflowConsumer(self.signer.verifier(), POLICY, shots=64)
        tampered_payload = self.release.payload[:-1] + bytes([self.release.payload[-1] ^ 1])
        tampered = consumer.submit(replace(self.release, payload=tampered_payload), expected_job_id="job-A")
        self.assertEqual(tampered["status"], "REJECTED")
        self.assertIn("payload_digest_mismatch", tampered["reasons"])
        wrong_job = consumer.submit(self.release, expected_job_id="job-B")
        self.assertEqual(wrong_job["status"], "REJECTED")
        self.assertEqual(wrong_job["reasons"], ["job_id_mismatch"])
        not_release = consumer.submit({"payload": b"x"})
        self.assertEqual(not_release["status"], "REJECTED")
        self.assertEqual(not_release["reasons"], ["invalid_release_object"])

    def test_qiskit_consumer_validates_constructor_arguments(self):
        verifier = self.signer.verifier()
        with self.assertRaises(ValueError):
            QiskitWorkflowConsumer(verifier, POLICY, shots=0)
        with self.assertRaises(ValueError):
            QiskitWorkflowConsumer(verifier, POLICY, num_qubits=0)
        with self.assertRaises(ValueError):
            QiskitWorkflowConsumer(verifier, POLICY, num_qubits=11)
        with self.assertRaises(ValueError):
            QiskitWorkflowConsumer(verifier, "")
        with self.assertRaises(TypeError):
            QiskitWorkflowConsumer("not-a-verifier", POLICY)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
