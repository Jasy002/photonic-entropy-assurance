"""Restart, reset and simulated crash-boundary semantics (software prototype).

These tests model a process crash with ``SystemExit`` raised inside the gate
call (the gate catches ``Exception``, not ``BaseException``) and then restart a
fresh ``ReleaseGate``/``FreshnessLedger`` from the same files. They define the
software restart model only: they are not a hardware power-loss, RTL or
filesystem-durability test (no directory fsync is performed).
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pea.audit import AuditLogger
from pea.faults import normal_telemetry
from pea.gate import GateState, ReleaseGate
from pea.health_policy import assess_health
from pea.keys import Signer
from pea.ledger import FreshnessLedger
from pea.protocol import EvidenceContext, build_evidence_record, sign_record
from pea.source import SyntheticSource

POLICY = "demo-v1"
CONFIG_ID = "synthetic-config-001"
CALIBRATION_ID = "synthetic-calibration-001"
RECOVERY_TOKEN = b"restart-semantics-test-token"
FIRMWARE_DIGEST = hashlib.sha256(b"restart-semantics-firmware-v0.3").digest()


class RestartSemanticsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.ledger_path = self.tmp / "ledger.json"
        self.audit_path = self.tmp / "audit.jsonl"
        self.signer = Signer.generate()
        self.context = EvidenceContext(
            source_id="SYNTHETIC_TEST_SOURCE",
            acquisition_id="acq-restart",
            configuration_id=CONFIG_ID,
            calibration_id=CALIBRATION_ID,
            controller_id="gate-restart-test",
            firmware_digest=FIRMWARE_DIGEST,
            policy_version=POLICY,
        )
        self.source = SyntheticSource(seed=424242)

    def _new_gate(self, *, load_on_init: bool = True) -> ReleaseGate:
        ledger = FreshnessLedger(self.ledger_path, load_on_init=load_on_init)
        return ReleaseGate(
            self.signer.verifier(),
            ledger,
            approved_policy_version=POLICY,
            approved_configuration_ids={CONFIG_ID},
            approved_calibration_ids={CALIBRATION_ID},
            gate_id="gate-restart-test",
            recovery_token=RECOVERY_TOKEN,
            audit_logger=AuditLogger(self.audit_path),
        )

    def _started_gate(self) -> ReleaseGate:
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        return gate

    def _bundle(self, counter: int, job_id: str = "job-A"):
        batch = self.source.acquire(job_id, 2048)
        telemetry = normal_telemetry(
            batch,
            rng=random.Random(f"pea-restart-test:{job_id}:{counter}"),
            session_id="syn-session-restart",
        )
        health = assess_health(
            batch.payload,
            telemetry,
            expected_batch_id=batch.batch_id,
            expected_configuration_id=CONFIG_ID,
            expected_calibration_id=CALIBRATION_ID,
        )
        record = build_evidence_record(
            batch,
            health,
            counter=counter,
            context=self.context,
            key_id=self.signer.key_id,
        )
        return batch, health, record, sign_record(record, self.signer)

    def _events(self) -> list[str]:
        return [event["event"] for event in AuditLogger(self.audit_path).read_events()]

    # ---------------------------------------------------- crash before commit

    def test_crash_before_ledger_replace_leaves_old_state_and_retry_succeeds(self):
        gate = self._started_gate()
        bundle = self._bundle(1)

        # SystemExit is not caught by Ledger.write/commit or ReleaseGate.authorize,
        # so it models the process dying after the temp file was written/fsynced
        # but before the atomic os.replace made it the ledger.
        with patch("pea.ledger.os.replace", side_effect=SystemExit("simulated crash before replace")):
            with self.assertRaises(SystemExit):
                gate.authorize(*bundle, expected_job_id="job-A")

        self.assertEqual(gate.last_counter, 0)
        self.assertEqual(gate.state, GateState.RELEASE)
        leftovers = list(self.tmp.glob("ledger.json.*.tmp"))
        self.assertEqual(len(leftovers), 1)
        # The leftover temp file is a complete, checksum-valid ledger document with
        # counter 1, but it was never renamed and must be ignored by a restart.
        temp_doc = json.loads(leftovers[0].read_text(encoding="utf-8"))
        self.assertEqual(temp_doc["payload"]["last_counter"], 1)

        restarted = self._started_gate()
        self.assertEqual(restarted.last_counter, 0)
        accepted = restarted.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(restarted.last_counter, 1)

        # A second restart still ignores the stale temp file and rejects replay.
        second = self._started_gate()
        self.assertEqual(second.last_counter, 1)
        replay = second.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("stale_or_replayed_counter", replay.reasons)
        self.assertIn("replayed_batch_id", replay.reasons)

    # ------------------------------------------- crash after atomic replace

    def test_crash_after_replace_before_in_memory_update_burns_batch(self):
        gate = self._started_gate()
        bundle = self._bundle(1)
        real_write = gate._ledger._write_atomic

        def write_then_crash(payload):
            real_write(payload)
            raise SystemExit("simulated crash after atomic replace")

        with patch.object(gate._ledger, "_write_atomic", side_effect=write_then_crash):
            with self.assertRaises(SystemExit):
                gate.authorize(*bundle, expected_job_id="job-A")

        # In-memory state was never updated, but the disk ledger is committed.
        self.assertEqual(gate.last_counter, 0)
        restarted = self._started_gate()
        self.assertEqual(restarted.last_counter, 1)
        replay = restarted.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("stale_or_replayed_counter", replay.reasons)
        self.assertIn("replayed_batch_id", replay.reasons)
        self.assertIn("replayed_evidence_id", replay.reasons)
        self.assertEqual(restarted.last_counter, 1)
        self.assertEqual(restarted.state, GateState.WAIT_REQUEST)

        # A fresh higher-counter bundle is still serviceable after restart.
        next_bundle = self._bundle(2)
        accepted = restarted.authorize(*next_bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(restarted.last_counter, 2)

    def test_crash_after_commit_before_release_audit_burns_batch(self):
        gate = self._started_gate()
        bundle = self._bundle(1)
        original_log = gate._audit.log

        def crash_on_release_event(event, **fields):
            if event == "released":
                raise SystemExit("simulated crash before release audit/return")
            return original_log(event, **fields)

        with patch.object(gate._audit, "log", side_effect=crash_on_release_event):
            with self.assertRaises(SystemExit):
                gate.authorize(*bundle, expected_job_id="job-A")

        # No "released" audit record, but the freshness state is on disk and the
        # batch is burned: the caller never received an ApprovedRelease.
        self.assertNotIn("released", self._events())
        restarted = self._started_gate()
        self.assertEqual(restarted.last_counter, 1)
        replay = restarted.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("replayed_batch_id", replay.reasons)
        next_bundle = self._bundle(2)
        self.assertTrue(restarted.authorize(*next_bundle, expected_job_id="job-A").accepted)

    def test_partial_audit_line_on_restart_faults_until_audit_repaired(self):
        gate = self._started_gate()
        first = self._bundle(1)
        self.assertTrue(gate.authorize(*first, expected_job_id="job-A").accepted)
        good_audit = self.audit_path.read_bytes()

        # Model a process dying midway through the JSONL audit append: the ledger
        # has committed counter 1, but the audit chain ends in a partial record.
        self.audit_path.write_bytes(good_audit + b'{"event":"released","seq":')
        boot = self._new_gate(load_on_init=False)
        self.assertFalse(boot.self_check())
        self.assertEqual(boot.state, GateState.FAULT)
        self.assertFalse(boot.recover(RECOVERY_TOKEN))  # audit chain still broken
        self.assertEqual(boot.state, GateState.FAULT)
        self.assertEqual(boot.last_counter, 0)  # ledger not yet reloaded

        # Repair means restoring the valid audit prefix (the missing released
        # record is not reconstructed); freshness still comes from the ledger.
        self.audit_path.write_bytes(good_audit)
        self.assertTrue(boot.recover(RECOVERY_TOKEN))
        self.assertEqual(boot.last_counter, 1)
        replay = boot.authorize(*first, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("replayed_batch_id", replay.reasons)
        second = self._bundle(2)
        self.assertTrue(boot.authorize(*second, expected_job_id="job-A").accepted)
        self.assertEqual(boot.last_counter, 2)

    # --------------------------------------------- handled write failure (OSError)

    def test_ledger_write_oserror_faults_gate_cleans_temp_and_recovers_on_old_ledger(self):
        gate = self._started_gate()
        bundle = self._bundle(1)
        with patch("pea.ledger.os.replace", side_effect=OSError("simulated disk full")):
            decision = gate.authorize(*bundle, expected_job_id="job-A")

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reasons, ("ledger_commit_failed",))
        self.assertEqual(gate.state, GateState.FAULT)
        self.assertEqual(gate.last_counter, 0)
        self.assertEqual(list(self.tmp.glob("ledger.json.*.tmp")), [])
        self.assertEqual(gate.reset(), GateState.FAULT)  # sticky fault
        self.assertEqual(gate.authorize(*bundle, expected_job_id="job-A").reasons, ("gate_faulted",))

        # Recovery reloads the intact old ledger; the uncommitted request can retry.
        self.assertTrue(gate.recover(RECOVERY_TOKEN))
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)
        self.assertEqual(gate.last_counter, 0)
        accepted = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)

    # ------------------------------------------------ invalid ledger on restart

    def test_checksum_failure_on_restart_faults_until_ledger_restored_and_token_given(self):
        gate = self._started_gate()
        first = self._bundle(1)
        self.assertTrue(gate.authorize(*first, expected_job_id="job-A").accepted)
        saved = self.ledger_path.read_bytes()

        # Roll back only the JSON field without recomputing the integrity checksum:
        # this is tamper/corruption detection, not rollback resistance (an adversary
        # who can write the file can recompute the unkeyed checksum).
        document = json.loads(saved.decode("utf-8"))
        document["payload"]["last_counter"] = 0
        self.ledger_path.write_text(json.dumps(document), encoding="utf-8")

        boot = self._new_gate(load_on_init=False)
        self.assertFalse(boot.self_check())
        self.assertEqual(boot.state, GateState.FAULT)
        self.assertFalse(boot.recover(RECOVERY_TOKEN))  # still invalid on disk
        self.assertEqual(boot.state, GateState.FAULT)

        self.ledger_path.write_bytes(saved)
        self.assertTrue(boot.recover(RECOVERY_TOKEN))
        self.assertEqual(boot.last_counter, 1)
        replay = boot.authorize(*first, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("replayed_batch_id", replay.reasons)
        second = self._bundle(2)
        self.assertTrue(boot.authorize(*second, expected_job_id="job-A").accepted)

    # ------------------------------------------------------------ reset model

    def test_reset_returns_to_boot_preserves_ledger_and_requires_self_check(self):
        gate = self._started_gate()
        first = self._bundle(1)
        self.assertTrue(gate.authorize(*first, expected_job_id="job-A").accepted)

        self.assertEqual(gate.reset(), GateState.BOOT)
        self.assertEqual(gate.reset(), GateState.BOOT)  # idempotent
        self.assertEqual(gate.last_counter, 1)
        second = self._bundle(2)
        denied = gate.authorize(*second, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("self_check_required",))
        self.assertEqual(gate.last_counter, 1)

        self.assertTrue(gate.self_check())
        replay = gate.authorize(*first, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("replayed_batch_id", replay.reasons)
        accepted = gate.authorize(*second, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(gate.last_counter, 2)

    def test_startup_before_self_check_cannot_release_and_restart_requires_self_check(self):
        gate = self._started_gate()
        bundle = self._bundle(1)
        restarted = self._new_gate()
        self.assertEqual(restarted.state, GateState.BOOT)
        denied = restarted.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("self_check_required",))
        self.assertEqual(restarted.last_counter, 0)
        self.assertTrue(restarted.self_check())
        self.assertTrue(restarted.authorize(*bundle, expected_job_id="job-A").accepted)


if __name__ == "__main__":
    unittest.main()
