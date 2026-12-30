"""Tests for the hash-chained audit log and its tamper-detection behaviour."""
from __future__ import annotations

import hashlib
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pea.audit import (
    AUDIT_HASH_DOMAIN,
    GENESIS_HASH,
    AuditError,
    AuditIntegrityError,
    AuditLogger,
)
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
RECOVERY_TOKEN = b"audit-integrity-test-token"
FIRMWARE_DIGEST = hashlib.sha256(b"audit-integrity-firmware-v0.3").digest()


def _expected_hash(record_without_entry_hash: dict) -> str:
    body = json.dumps(record_without_entry_hash, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(AUDIT_HASH_DOMAIN + body.encode("utf-8")).hexdigest()


class AuditChainUnitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.path = self.tmp / "audit.jsonl"

    def _log_three(self) -> AuditLogger:
        logger = AuditLogger(self.path)
        logger.log("first", value=1)
        logger.log("second", value=2)
        logger.log("third", value=3)
        return logger

    def test_chain_links_records_and_verify_returns_head(self):
        logger = self._log_three()
        count, head = logger.verify()
        self.assertEqual(count, 3)
        self.assertEqual(len(head), 64)
        events = logger.read_events()
        self.assertEqual([event["seq"] for event in events], [1, 2, 3])
        self.assertEqual([event["event"] for event in events], ["first", "second", "third"])
        self.assertEqual(events[0]["prev_hash"], GENESIS_HASH)
        for index, event in enumerate(events):
            body = {key: value for key, value in event.items() if key != "entry_hash"}
            self.assertEqual(event["entry_hash"], _expected_hash(body))
            self.assertEqual(event["entry_hash"], head if index == len(events) - 1 else events[index + 1]["prev_hash"])
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(json.loads(lines[-1])["entry_hash"], head)

    def test_missing_or_none_path_is_an_empty_valid_chain(self):
        missing = AuditLogger(self.tmp / "never-written.jsonl")
        self.assertEqual(missing.verify(), (0, GENESIS_HASH))
        self.assertEqual(missing.read_events(), [])
        memory = AuditLogger(None)
        memory.log("ignored", value=1)
        self.assertEqual(memory.verify(), (0, GENESIS_HASH))
        self.assertEqual(memory.read_events(), [])

    def test_append_continues_chain_across_logger_instances(self):
        first = AuditLogger(self.path)
        second = AuditLogger(self.path)
        first.log("one")
        second.log("two")
        first.log("three")  # stale instance must re-read the head before appending
        events = AuditLogger(self.path).read_events()
        self.assertEqual([event["event"] for event in events], ["one", "two", "three"])
        self.assertEqual([event["seq"] for event in events], [1, 2, 3])
        self.assertEqual(events[2]["prev_hash"], events[1]["entry_hash"])

    def test_edit_insert_or_delete_line_is_detected(self):
        self._log_three()
        original_lines = self.path.read_text(encoding="utf-8").splitlines()
        inspect = AuditLogger(self.path)

        with self.subTest(variant="edit_field"):
            record = json.loads(original_lines[1])
            record["value"] = 999
            self.path.write_text(
                "\n".join([original_lines[0], json.dumps(record, sort_keys=True, separators=(",", ":")), original_lines[2]]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(AuditIntegrityError):
                inspect.verify()
            with self.assertRaises(AuditIntegrityError):
                inspect.read_events()
            with self.assertRaises(AuditIntegrityError):
                inspect.log("after-tamper")
            self.path.write_text("\n".join(original_lines) + "\n", encoding="utf-8")

        with self.subTest(variant="delete_middle"):
            self.path.write_text("\n".join([original_lines[0], original_lines[2]]) + "\n", encoding="utf-8")
            with self.assertRaises(AuditIntegrityError):
                inspect.verify()

        with self.subTest(variant="reorder"):
            self.path.write_text("\n".join([original_lines[1], original_lines[0], original_lines[2]]) + "\n", encoding="utf-8")
            with self.assertRaises(AuditIntegrityError):
                inspect.verify()

        self.path.write_text("\n".join(original_lines) + "\n", encoding="utf-8")
        self.assertEqual(inspect.verify()[0], 3)

    def test_blank_partial_and_duplicate_key_lines_are_detected(self):
        self._log_three()
        original = self.path.read_text(encoding="utf-8")
        logger = AuditLogger(self.path)
        for suffix in ("\n", '{"event":"truncated"\n', '{"event":"dup","event":"dup"}\n'):
            with self.subTest(suffix=suffix[:20]):
                self.path.write_text(original + suffix, encoding="utf-8")
                with self.assertRaises(AuditIntegrityError):
                    logger.verify()
        with self.subTest(variant="missing_trailing_newline"):
            self.path.write_text(original.rstrip("\n"), encoding="utf-8")
            with self.assertRaises(AuditIntegrityError):
                logger.verify()
        self.path.write_text(original, encoding="utf-8")
        self.assertEqual(logger.verify()[0], 3)

    def test_reserved_fields_and_invalid_events_are_rejected(self):
        logger = AuditLogger(self.path)
        for fields in ({"seq": 1}, {"prev_hash": "x"}, {"entry_hash": "x"}, {"utc_time": "x"}):
            with self.subTest(fields=fields):
                with self.assertRaises(AuditError):
                    logger.log("event", **fields)
        with self.assertRaises(AuditError):
            logger.log("")
        with self.assertRaises(AuditError):
            logger.log(123)  # type: ignore[arg-type]
        self.assertFalse(self.path.exists())
        self.assertEqual(logger.verify(), (0, GENESIS_HASH))

    def test_tail_truncation_without_external_anchor_is_not_detected(self):
        logger = self._log_three()
        count, head = logger.verify()
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
        shorter_count, shorter_head = logger.verify()
        self.assertEqual(shorter_count, count - 1)
        self.assertNotEqual(shorter_head, head)
        # The chain itself is still internally valid: truncation is a documented
        # limit of an unanchored hash chain, so the head must be anchored elsewhere.
        self.assertEqual(shorter_head, json.loads(lines[-2])["entry_hash"])


class AuditGateIntegrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.ledger_path = self.tmp / "ledger.json"
        self.audit_path = self.tmp / "audit.jsonl"
        self.signer = Signer.generate()
        self.source = SyntheticSource(seed=86420)
        self.context = EvidenceContext(
            source_id="SYNTHETIC_TEST_SOURCE",
            acquisition_id="acq-audit-integrity",
            configuration_id=CONFIG_ID,
            calibration_id=CALIBRATION_ID,
            controller_id="gate-audit-integrity-test",
            firmware_digest=FIRMWARE_DIGEST,
            policy_version=POLICY,
        )

    def _new_gate(self, *, load_on_init: bool = True) -> ReleaseGate:
        return ReleaseGate(
            self.signer.verifier(),
            FreshnessLedger(self.ledger_path, load_on_init=load_on_init),
            approved_policy_version=POLICY,
            approved_configuration_ids={CONFIG_ID},
            approved_calibration_ids={CALIBRATION_ID},
            gate_id="gate-audit-integrity-test",
            recovery_token=RECOVERY_TOKEN,
            audit_logger=AuditLogger(self.audit_path),
        )

    def _bundle(self, counter: int):
        batch = self.source.acquire("job-A", 2048)
        telemetry = normal_telemetry(
            batch,
            rng=random.Random(f"pea-audit-test:{counter}:{batch.batch_id}"),
            session_id="syn-session-audit",
        )
        health = assess_health(
            batch.payload,
            telemetry,
            expected_batch_id=batch.batch_id,
            expected_configuration_id=CONFIG_ID,
            expected_calibration_id=CALIBRATION_ID,
        )
        record = build_evidence_record(batch, health, counter, self.context, self.signer.key_id)
        return batch, health, record, sign_record(record, self.signer)

    def test_gate_self_check_faults_on_tampered_audit_and_recover_requires_repair(self):
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        original = self.audit_path.read_bytes()
        lines = original.decode("utf-8").splitlines()
        record = json.loads(lines[0])
        record["event"] = "tampered"
        lines[0] = json.dumps(record, sort_keys=True, separators=(",", ":"))
        self.audit_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        boot = self._new_gate(load_on_init=False)
        self.assertFalse(boot.self_check())
        self.assertEqual(boot.state, GateState.FAULT)
        self.assertFalse(boot.recover(RECOVERY_TOKEN))  # audit chain still broken
        self.assertEqual(boot.state, GateState.FAULT)
        self.assertEqual(boot.authorize(*self._bundle(1), expected_job_id="job-A").reasons, ("gate_faulted",))

        self.audit_path.write_bytes(original)
        self.assertTrue(boot.recover(RECOVERY_TOKEN))
        self.assertEqual(boot.state, GateState.WAIT_REQUEST)
        accepted = boot.authorize(*self._bundle(1), expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)

    def test_runtime_audit_tamper_faults_release_after_ledger_commit_and_burns_batch(self):
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        original_audit = self.audit_path.read_bytes()

        # Out-of-band edit after self-check but before the request.
        self.audit_path.write_bytes(original_audit + b"not-json\n")
        bundle = self._bundle(1)
        decision = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reasons, ("audit_log_failed",))
        self.assertEqual(gate.state, GateState.FAULT)
        # The ledger commit happened before the audit append failed: the batch is burned.
        self.assertEqual(gate.last_counter, 1)
        self.assertEqual(gate.authorize(*bundle, expected_job_id="job-A").reasons, ("gate_faulted",))

        # Repairing the audit file allows token-authorised recovery on the committed ledger;
        # the burned batch stays rejected and a fresh higher counter is accepted.
        self.audit_path.write_bytes(original_audit)
        self.assertTrue(gate.recover(RECOVERY_TOKEN))
        replay = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("replayed_batch_id", replay.reasons)
        self.assertNotIn("audit_log_failed", replay.reasons)
        next_bundle = self._bundle(2)
        accepted = gate.authorize(*next_bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(gate.last_counter, 2)
        self.assertEqual(AuditLogger(self.audit_path).verify()[0] >= 1, True)

    def test_audit_write_failure_in_denial_path_faults_gate(self):
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        original_audit = self.audit_path.read_bytes()
        self.audit_path.write_bytes(original_audit + b"broken\n")
        # Modify payload so the request is a policy denial; the denial audit write fails.
        batch, health, record, signature = self._bundle(1)
        tampered = batch.__class__(batch_id=batch.batch_id, job_id=batch.job_id, payload=batch.payload[:-1])
        decision = gate.authorize(tampered, health, record, signature, "job-A")
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reasons[-1], "audit_log_failed")
        self.assertIn("payload_digest_mismatch", decision.reasons)
        self.assertEqual(gate.state, GateState.FAULT)
        self.assertEqual(gate.last_counter, 0)
        self.audit_path.write_bytes(original_audit)
        self.assertTrue(gate.recover(RECOVERY_TOKEN))
        self.assertTrue(gate.authorize(batch, health, record, signature, "job-A").accepted)


if __name__ == "__main__":
    unittest.main()
