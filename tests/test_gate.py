"""Tests for the fail-closed release gate: state machine, binding, persistence, faults."""
from __future__ import annotations

import hashlib
import random
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pea.audit import AuditLogger
from pea.gate import GateState, ReleaseGate
from pea.faults import normal_telemetry
from pea.health_policy import assess_health
from pea.keys import Signer
from pea.ledger import FreshnessLedger, LedgerError
from pea.protocol import (
    HEALTH_POLICY_ID,
    EvidenceContext,
    build_evidence_record,
    sign_record,
)
from pea.source import SyntheticBatch, SyntheticSource

POLICY = "demo-v1"
RECOVERY_TOKEN = b"unit-test-recovery-token"
FIRMWARE_DIGEST = hashlib.sha256(b"unit-test-firmware-v0.3").digest()


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.ledger_path = self.tmp / "ledger.json"
        self.audit_path = self.tmp / "audit.jsonl"
        self.signer = Signer.generate()
        self.verifier = self.signer.verifier()
        self.context = EvidenceContext(
            source_id="SYNTHETIC_TEST_SOURCE",
            acquisition_id="acq-001",
            configuration_id="cfg-001",
            calibration_id="cal-001",
            controller_id="gate-unit-test",
            firmware_digest=FIRMWARE_DIGEST,
            policy_version=POLICY,
        )
        self.source = SyntheticSource(seed=12345)
        self.gate = self._new_gate()
        self.assertTrue(self.gate.self_check())

    def _new_gate(self, *, load_on_init: bool = True) -> ReleaseGate:
        ledger = FreshnessLedger(self.ledger_path, load_on_init=load_on_init)
        return ReleaseGate(
            self.verifier,
            ledger,
            approved_policy_version=POLICY,
            approved_configuration_ids={"cfg-001"},
            approved_calibration_ids={"cal-001"},
            gate_id="gate-unit-test",
            recovery_token=RECOVERY_TOKEN,
            audit_logger=AuditLogger(self.audit_path),
        )

    def _bundle(
        self,
        counter: int,
        job_id: str = "job-A",
        *,
        context: EvidenceContext | None = None,
        health_policy_id: str = HEALTH_POLICY_ID,
        batch=None,
        signer: Signer | None = None,
    ):
        if batch is None:
            batch = self.source.acquire(job_id, 2048)
        telemetry = normal_telemetry(
            batch, rng=random.Random(f"pea-gate-test:{job_id}:{counter}"), session_id="syn-session-gate"
        )
        health = assess_health(batch.payload, telemetry, expected_batch_id=batch.batch_id)
        signer = signer or self.signer
        record = build_evidence_record(
            batch,
            health,
            counter=counter,
            context=context or self.context,
            key_id=signer.key_id,
            health_policy_id=health_policy_id,
        )
        return batch, health, record, sign_record(record, signer)

    # --- lifecycle ----------------------------------------------------------

    def test_release_denied_before_self_check(self):
        gate = self._new_gate()
        bundle = self._bundle(1)
        denied = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("self_check_required",))
        self.assertEqual(gate.state, GateState.BOOT)
        self.assertTrue(gate.self_check())
        accepted = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertIsNotNone(accepted.release)

    def test_valid_batch_releases_immutable_object_and_consumes_state(self):
        batch, health, record, signature = self._bundle(1)
        decision = self.gate.authorize(batch, health, record, signature, "job-A")
        self.assertTrue(decision.accepted, decision.reasons)
        self.assertEqual(decision.reasons, ())
        self.assertEqual(decision.state, GateState.WAIT_REQUEST)
        release = decision.release
        self.assertIsNotNone(release)
        self.assertIs(type(release.payload), bytes)
        self.assertEqual(release.payload, batch.payload)
        self.assertEqual(release.evidence, record)
        self.assertEqual(release.signature, signature)
        self.assertEqual(release.gate_id, "gate-unit-test")
        self.assertEqual(self.gate.state, GateState.WAIT_REQUEST)
        self.assertEqual(self.gate.last_counter, 1)
        self.assertTrue(FreshnessLedger(self.ledger_path).batch_consumed(batch.batch_id))

    # --- integrity and binding ---------------------------------------------

    def test_modified_payload_is_rejected_without_consuming_state(self):
        batch, health, record, signature = self._bundle(1)
        tampered = replace(batch, payload=batch.payload[:-1] + bytes([batch.payload[-1] ^ 1]))
        denied = self.gate.authorize(tampered, health, record, signature, "job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("payload_digest_mismatch",))
        self.assertIsNone(denied.release)
        self.assertEqual(self.gate.last_counter, 0)
        accepted = self.gate.authorize(batch, health, record, signature, "job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)

    def test_wrong_job_is_rejected_without_consuming_evidence(self):
        bundle = self._bundle(1)
        denied = self.gate.authorize(*bundle, expected_job_id="job-B")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("job_id_mismatch",))
        accepted = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)

    def test_tampered_evidence_field_fails_authentication(self):
        batch, health, record, signature = self._bundle(1)
        tampered_record = replace(record, controller_id="attacker-controller")
        denied = self.gate.authorize(batch, health, tampered_record, signature, "job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("invalid_evidence_authentication",))

    def test_evidence_signed_by_untrusted_key_is_rejected(self):
        attacker = Signer.generate()
        bundle = self._bundle(1, signer=attacker)
        denied = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("invalid_evidence_authentication",))

    def test_batch_id_and_sample_count_mismatches_are_rejected(self):
        batch, health, record, signature = self._bundle(1)
        other_batch = replace(batch, batch_id="syn-batch-999999")
        denied = self.gate.authorize(other_batch, health, record, signature, "job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("batch_id_mismatch",))

        short = replace(batch, payload=batch.payload[:-1])
        denied_short = self.gate.authorize(short, health, record, signature, "job-A")
        self.assertFalse(denied_short.accepted)
        self.assertIn("payload_digest_mismatch", denied_short.reasons)
        self.assertIn("sample_count_mismatch", denied_short.reasons)

    def test_policy_version_mismatch_is_rejected(self):
        other_policy_context = replace(self.context, policy_version="other-policy")
        bundle = self._bundle(1, context=other_policy_context)
        denied = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("policy_version_mismatch",))

    def test_health_policy_mismatch_is_rejected(self):
        bundle = self._bundle(1, health_policy_id="other-health-policy")
        denied = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("health_policy_mismatch",))

    def test_unapproved_configuration_or_calibration_is_rejected(self):
        bundle_cfg = self._bundle(1, context=replace(self.context, configuration_id="cfg-999"))
        denied_cfg = self.gate.authorize(*bundle_cfg, expected_job_id="job-A")
        self.assertEqual(denied_cfg.reasons, ("configuration_not_approved",))

        bundle_cal = self._bundle(1, context=replace(self.context, calibration_id="cal-999"))
        denied_cal = self.gate.authorize(*bundle_cal, expected_job_id="job-A")
        self.assertEqual(denied_cal.reasons, ("calibration_not_approved",))

    # --- health -------------------------------------------------------------

    def test_unhealthy_batch_is_rejected(self):
        unhealthy = SyntheticBatch(batch_id="syn-batch-000099", job_id="job-A", payload=bytes(512))
        bundle = self._bundle(1, batch=unhealthy)
        denied = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertIn("health_check_failed", denied.reasons)
        self.assertIn("evidence_reports_health_failure", denied.reasons)
        self.assertEqual(self.gate.state, GateState.WAIT_REQUEST)
        self.assertEqual(self.gate.last_counter, 0)

    def test_health_report_substitution_is_detected(self):
        batch, health, record, signature = self._bundle(1)
        other_batch = self.source.acquire("job-A", 2048)
        other_telemetry = normal_telemetry(
            other_batch, rng=random.Random("pea-gate-substitute"), session_id="syn-session-gate"
        )
        substituted_report = assess_health(
            other_batch.payload, other_telemetry, expected_batch_id=other_batch.batch_id
        )
        self.assertTrue(substituted_report.passed)
        denied = self.gate.authorize(batch, substituted_report, record, signature, "job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("health_report_digest_mismatch",))

        malformed = self.gate.authorize(batch, None, record, signature, "job-A")
        self.assertFalse(malformed.accepted)
        self.assertEqual(malformed.reasons, ("malformed_health_report",))
        self.assertEqual(self.gate.last_counter, 0)

    def test_malformed_inputs_fail_closed_without_crashing(self):
        bundle = self._bundle(1)
        batch, health, record, signature = bundle
        self.assertEqual(self.gate.authorize(batch, health, None, signature, "job-A").reasons, ("malformed_evidence",))
        self.assertEqual(self.gate.authorize(batch, health, {"job_id": "job-A"}, signature, "job-A").reasons, ("malformed_evidence",))
        self.assertEqual(self.gate.authorize(batch, health, record, None, "job-A").reasons, ("invalid_evidence_authentication",))
        self.assertEqual(self.gate.authorize(batch, health, record, "bad", "job-A").reasons, ("invalid_evidence_authentication",))
        self.assertEqual(self.gate.authorize(object(), health, record, signature, "job-A").reasons, ("malformed_batch_or_job",))
        self.assertEqual(self.gate.authorize(batch, health, record, signature, None).reasons, ("malformed_batch_or_job",))
        self.assertEqual(self.gate.state, GateState.WAIT_REQUEST)
        accepted = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)

    # --- freshness / replay -------------------------------------------------

    def test_replay_is_rejected_on_same_gate(self):
        bundle = self._bundle(1)
        first = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(first.accepted, first.reasons)
        second = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(second.accepted)
        self.assertEqual(
            second.reasons,
            ("stale_or_replayed_counter", "replayed_batch_id", "replayed_evidence_id"),
        )
        self.assertIsNone(second.release)
        self.assertEqual(self.gate.state, GateState.WAIT_REQUEST)

    def test_replay_is_rejected_after_gate_restart(self):
        bundle = self._bundle(1)
        self.assertTrue(self.gate.authorize(*bundle, expected_job_id="job-A").accepted)
        restarted = self._new_gate()
        self.assertEqual(restarted.last_counter, 1)
        self.assertTrue(restarted.self_check())
        denied = restarted.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertIn("stale_or_replayed_counter", denied.reasons)
        self.assertIn("replayed_batch_id", denied.reasons)
        self.assertIn("replayed_evidence_id", denied.reasons)

    def test_replay_is_rejected_after_reset_and_self_check(self):
        bundle = self._bundle(1)
        self.assertTrue(self.gate.authorize(*bundle, expected_job_id="job-A").accepted)
        self.assertEqual(self.gate.reset(), GateState.BOOT)
        self.assertEqual(
            self.gate.authorize(*bundle, expected_job_id="job-A").reasons, ("self_check_required",)
        )
        self.assertTrue(self.gate.self_check())
        denied = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertIn("stale_or_replayed_counter", denied.reasons)

    def test_sequential_batches_need_strictly_increasing_counters(self):
        bundle1 = self._bundle(1)
        bundle2 = self._bundle(2)
        self.assertTrue(self.gate.authorize(*bundle1, expected_job_id="job-A").accepted)
        self.assertTrue(self.gate.authorize(*bundle2, expected_job_id="job-A").accepted)
        bundle5 = self._bundle(5)
        self.assertTrue(self.gate.authorize(*bundle5, expected_job_id="job-A").accepted)
        late = self._bundle(3)
        denied = self.gate.authorize(*late, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertIn("stale_or_replayed_counter", denied.reasons)
        self.assertEqual(self.gate.last_counter, 5)
        bundle6 = self._bundle(6)
        self.assertTrue(self.gate.authorize(*bundle6, expected_job_id="job-A").accepted)
        self.assertEqual(self.gate.last_counter, 6)

    def test_reused_counter_with_new_batch_is_rejected(self):
        bundle1 = self._bundle(1)
        self.assertTrue(self.gate.authorize(*bundle1, expected_job_id="job-A").accepted)
        reused_counter = self._bundle(1)  # different batch and evidence, same counter
        denied = self.gate.authorize(*reused_counter, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertIn("stale_or_replayed_counter", denied.reasons)

    # --- faults and recovery ------------------------------------------------

    def test_ledger_commit_failure_latches_fault_and_recovery_works(self):
        bundle = self._bundle(1)
        with patch.object(self.gate._ledger, "commit", side_effect=LedgerError("simulated disk failure")):
            decision = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reasons, ("ledger_commit_failed",))
        self.assertEqual(self.gate.state, GateState.FAULT)
        self.assertEqual(self.gate.last_counter, 0)

        self.assertEqual(self.gate.reset(), GateState.FAULT)
        faulted = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertEqual(faulted.reasons, ("gate_faulted",))
        self.assertFalse(self.gate.self_check())
        self.assertFalse(self.gate.recover(b"wrong-token"))
        self.assertFalse(self.gate.recover(None))  # type: ignore[arg-type]
        self.assertEqual(self.gate.state, GateState.FAULT)
        self.assertTrue(self.gate.recover(RECOVERY_TOKEN))
        self.assertEqual(self.gate.state, GateState.WAIT_REQUEST)
        accepted = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)

    def test_corrupt_ledger_at_boot_faults_and_requires_repaired_state_and_token(self):
        bundle1 = self._bundle(1)
        self.assertTrue(self.gate.authorize(*bundle1, expected_job_id="job-A").accepted)
        saved = self.ledger_path.read_bytes()
        self.ledger_path.write_text("{corrupt", encoding="utf-8")
        bundle2 = self._bundle(2)

        boot = self._new_gate(load_on_init=False)
        self.assertFalse(boot.self_check())
        self.assertEqual(boot.state, GateState.FAULT)
        self.assertEqual(boot.authorize(*bundle2, expected_job_id="job-A").reasons, ("gate_faulted",))
        self.assertFalse(boot.recover(RECOVERY_TOKEN))  # ledger still corrupt
        self.assertEqual(boot.state, GateState.FAULT)

        self.ledger_path.write_bytes(saved)
        self.assertFalse(boot.recover(b"wrong-token"))
        self.assertTrue(boot.recover(RECOVERY_TOKEN))
        accepted = boot.authorize(*bundle2, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(boot.last_counter, 2)

    def test_unexpected_internal_error_latches_fault(self):
        bundle = self._bundle(1)
        with patch.object(self.gate._ledger, "is_fresh", side_effect=RuntimeError("boom")):
            decision = self.gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reasons, ("internal_error",))
        self.assertEqual(self.gate.state, GateState.FAULT)
        self.assertTrue(self.gate.recover(RECOVERY_TOKEN))
        self.assertTrue(self.gate.authorize(*bundle, expected_job_id="job-A").accepted)

    def test_recover_is_refused_when_not_in_fault(self):
        self.assertFalse(self.gate.recover(RECOVERY_TOKEN))
        self.assertEqual(self.gate.state, GateState.WAIT_REQUEST)

    # --- audit --------------------------------------------------------------

    def test_audit_log_records_decisions_without_secret_or_payload_data(self):
        batch, health, record, signature = self._bundle(1)
        self.assertTrue(self.gate.authorize(batch, health, record, signature, "job-A").accepted)
        tampered = replace(batch, payload=batch.payload[:-1] + bytes([batch.payload[-1] ^ 1]))
        self.assertFalse(self.gate.authorize(tampered, health, record, signature, "job-A").accepted)

        events = AuditLogger(self.audit_path).read_events()
        names = [event["event"] for event in events]
        self.assertIn("self_check_started", names)
        self.assertIn("self_check_passed", names)
        self.assertIn("released", names)
        self.assertIn("denied", names)
        released = [event for event in events if event["event"] == "released"][0]
        self.assertEqual(released["batch_id"], batch.batch_id)
        self.assertEqual(released["evidence_id"], record.evidence_id.hex())
        self.assertEqual(released["counter"], 1)
        self.assertNotIn("signature", released)
        raw_text = self.audit_path.read_text(encoding="utf-8")
        self.assertNotIn(self.signer.private_bytes().hex(), raw_text)
        self.assertNotIn(signature.hex(), raw_text)


if __name__ == "__main__":
    unittest.main()
