"""Tests for the software key-lifecycle registry and its gate/consumer integration."""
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
from pea.consumer import MockVerifiedConsumer
from pea.faults import normal_telemetry
from pea.gate import GateState, ReleaseGate
from pea.health_policy import assess_health
from pea.keyring import KeyLifecycleError, KeyRegistry
from pea.keys import Signer, Verifier
from pea.ledger import FreshnessLedger
from pea.protocol import EvidenceContext, build_evidence_record, sign_record
from pea.source import SyntheticSource

POLICY = "demo-v1"
CONFIG_ID = "synthetic-config-001"
CALIBRATION_ID = "synthetic-calibration-001"
RECOVERY_TOKEN = b"key-lifecycle-test-token"
FIRMWARE_DIGEST = hashlib.sha256(b"key-lifecycle-firmware-v0.3").digest()


def _integrity(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class KeyRegistryTests(unittest.TestCase):
    def setUp(self):
        self.signer_a = Signer.generate()
        self.signer_b = Signer.generate()
        self.signer_c = Signer.generate()
        self.signer_d = Signer.generate()

    def test_register_rotate_and_retired_key_verification(self):
        registry = KeyRegistry()
        self.assertFalse(registry.has_trusted_key)
        self.assertEqual(registry.snapshot(), ())
        registry.register_active(self.signer_a.verifier())
        self.assertEqual(registry.active_key_id, self.signer_a.key_id)
        self.assertEqual(registry.trusted_key_ids, (self.signer_a.key_id,))
        snapshot = registry.snapshot()
        self.assertEqual(len(snapshot), 1)
        self.assertEqual(snapshot[0]["status"], "active")
        self.assertEqual(snapshot[0]["public_key_hex"], self.signer_a.verifier().public_key_bytes().hex())
        self.assertNotIn("private", snapshot[0])

        previous = registry.rotate(self.signer_b.verifier())
        self.assertEqual(previous, self.signer_a.key_id)
        self.assertEqual(registry.status(self.signer_a.key_id), "retired")
        self.assertEqual(registry.status(self.signer_b.key_id), "active")
        self.assertEqual(registry.active_key_id, self.signer_b.key_id)
        self.assertEqual(
            registry.trusted_key_ids,
            tuple(sorted((self.signer_a.key_id, self.signer_b.key_id))),
        )

        registry.register_retired(self.signer_c.verifier())
        self.assertEqual(registry.status(self.signer_c.key_id), "retired")
        self.assertEqual(registry.active_key_id, self.signer_b.key_id)

        message = b"key-lifecycle-message"
        for signer in (self.signer_a, self.signer_b, self.signer_c):
            with self.subTest(signer=signer.key_id):
                ok, reason = registry.authenticate(signer.key_id, message, signer.sign(message))
                self.assertTrue(ok)
                self.assertIsNone(reason)
        ok, reason = registry.authenticate(Signer.generate().key_id, message, self.signer_a.sign(message))
        self.assertFalse(ok)
        self.assertEqual(reason, "invalid_evidence_authentication")
        ok, reason = registry.authenticate(self.signer_a.key_id, message, self.signer_b.sign(message))
        self.assertFalse(ok)
        self.assertEqual(reason, "invalid_evidence_authentication")
        ok, reason = registry.authenticate(self.signer_a.key_id, message, b"bad")
        self.assertFalse(ok)
        self.assertEqual(reason, "invalid_evidence_authentication")

        with self.assertRaises(KeyLifecycleError):
            registry.register_retired(self.signer_b.verifier())
        with self.assertRaises(KeyLifecycleError):
            registry.register_active(Signer.generate().verifier())
        with self.assertRaises(TypeError):
            registry.register_active("not-a-verifier")  # type: ignore[arg-type]

    def test_revoke_remove_are_terminal_idempotent_and_fail_closed(self):
        registry = KeyRegistry.from_verifier(self.signer_a.verifier())
        message = b"terminal-state-message"
        registry.revoke(self.signer_a.key_id)
        self.assertEqual(registry.status(self.signer_a.key_id), "revoked")
        self.assertIsNone(registry.active_key_id)
        self.assertFalse(registry.has_trusted_key)
        ok, reason = registry.authenticate(self.signer_a.key_id, message, self.signer_a.sign(message))
        self.assertFalse(ok)
        self.assertEqual(reason, "key_revoked")
        registry.revoke(self.signer_a.key_id)  # idempotent
        with self.assertRaises(KeyLifecycleError):
            registry.remove(self.signer_a.key_id)
        with self.assertRaises(KeyLifecycleError):
            registry.rotate(self.signer_a.verifier())

        registry.rotate(self.signer_b.verifier())
        registry.register_retired(self.signer_c.verifier())
        registry.remove(self.signer_c.key_id)
        self.assertEqual(registry.status(self.signer_c.key_id), "removed")
        ok, reason = registry.authenticate(self.signer_c.key_id, message, self.signer_c.sign(message))
        self.assertFalse(ok)
        self.assertEqual(reason, "key_unavailable")
        registry.remove(self.signer_c.key_id)  # idempotent
        with self.assertRaises(KeyLifecycleError):
            registry.revoke(self.signer_c.key_id)
        with self.assertRaises(KeyLifecycleError):
            registry.rotate(self.signer_c.verifier())

        with self.assertRaises(KeyLifecycleError):
            registry.revoke("0" * 16)
        with self.assertRaises(KeyLifecycleError):
            registry.remove("0" * 16)
        with self.assertRaises(ValueError):
            registry.revoke("")
        with self.assertRaises(ValueError):
            registry.remove(None)  # type: ignore[arg-type]

    def test_persistent_registry_roundtrip_survives_restart_and_holds_no_private_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "keys.json"
            registry = KeyRegistry(path)
            registry.register_active(self.signer_a.verifier())
            registry.rotate(self.signer_b.verifier())
            registry.register_retired(self.signer_c.verifier())
            registry.revoke(self.signer_c.key_id)
            registry.rotate(self.signer_d.verifier())
            registry.remove(self.signer_b.key_id)

            raw = path.read_text(encoding="utf-8")
            document = json.loads(raw)
            self.assertEqual(document["payload"]["version"], "pea-keyring/0.1")
            for signer in (self.signer_a, self.signer_b, self.signer_c, self.signer_d):
                self.assertNotIn(signer.private_bytes().hex(), raw)
                self.assertNotIn(signer.to_pem().decode("ascii").splitlines()[1], raw)

            restarted = KeyRegistry(path)
            self.assertEqual(restarted.status(self.signer_a.key_id), "retired")
            self.assertEqual(restarted.status(self.signer_b.key_id), "removed")
            self.assertEqual(restarted.status(self.signer_c.key_id), "revoked")
            self.assertEqual(restarted.status(self.signer_d.key_id), "active")
            self.assertEqual(restarted.active_key_id, self.signer_d.key_id)
            self.assertEqual(
                restarted.trusted_key_ids,
                tuple(sorted((self.signer_a.key_id, self.signer_d.key_id))),
            )
            message = b"restart-message"
            self.assertTrue(restarted.authenticate(self.signer_a.key_id, message, self.signer_a.sign(message))[0])
            self.assertEqual(
                restarted.authenticate(self.signer_b.key_id, message, self.signer_b.sign(message)),
                (False, "key_unavailable"),
            )
            self.assertEqual(
                restarted.authenticate(self.signer_c.key_id, message, self.signer_c.sign(message)),
                (False, "key_revoked"),
            )
            self.assertTrue(restarted.authenticate(self.signer_d.key_id, message, self.signer_d.sign(message))[0])

    def test_load_rejects_tampering_malformed_structure_and_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / "missing.json"
            with self.assertRaises(KeyLifecycleError):
                KeyRegistry(missing, create_if_missing=False)
            empty = KeyRegistry(missing)
            self.assertEqual(len(empty), 0)
            self.assertTrue(missing.exists())

            base_path = root / "base.json"
            registry = KeyRegistry(base_path)
            registry.register_active(self.signer_a.verifier())
            registry.rotate(self.signer_b.verifier())
            base = json.loads(base_path.read_text(encoding="utf-8"))

            def write_variant(name: str, mutate) -> Path:
                document = json.loads(json.dumps(base))
                mutate(document)
                target = root / f"{name}.json"
                target.write_text(json.dumps(document), encoding="utf-8")
                return target

            def checksum_mismatch(doc):
                doc["payload"]["keys"][0]["status"] = "revoked"

            def wrong_key_id(doc):
                doc["payload"]["keys"][0]["key_id"] = "0" * 16

            def multiple_active(doc):
                for item in doc["payload"]["keys"]:
                    item["status"] = "active"

            def bad_status(doc):
                doc["payload"]["keys"][0]["status"] = "unknown"

            def bad_version(doc):
                doc["payload"]["version"] = "pea-keyring/9.9"

            def bad_public_key(doc):
                doc["payload"]["keys"][0]["public_key_hex"] = "zz" * 32

            def duplicate_key(doc):
                doc["payload"]["keys"].append(dict(doc["payload"]["keys"][0]))

            def recomputed(payload):
                document = {"payload": payload, "integrity_sha256": _integrity(payload)}
                return document

            def with_fresh_checksum(mutate):
                def apply(doc):
                    mutate(doc)
                    doc["integrity_sha256"] = _integrity(doc["payload"])
                return apply

            for name, mutate in (
                ("checksum_mismatch", checksum_mismatch),
                ("wrong_key_id", with_fresh_checksum(wrong_key_id)),
                ("multiple_active", with_fresh_checksum(multiple_active)),
                ("bad_status", with_fresh_checksum(bad_status)),
                ("bad_version", with_fresh_checksum(bad_version)),
                ("bad_public_key", with_fresh_checksum(bad_public_key)),
                ("duplicate_key", with_fresh_checksum(duplicate_key)),
            ):
                with self.subTest(variant=name):
                    with self.assertRaises(KeyLifecycleError):
                        KeyRegistry(write_variant(name, mutate))

            malformed = root / "malformed.json"
            malformed.write_text("{not json", encoding="utf-8")
            with self.assertRaises(KeyLifecycleError):
                KeyRegistry(malformed)
            duplicate_top_level = root / "duplicate_top_level.json"
            duplicate_top_level.write_text(
                '{"payload":{"version":"pea-keyring/0.1","keys":[]},'
                '"payload":{"version":"pea-keyring/0.1","keys":[]},'
                '"integrity_sha256":"' + "0" * 64 + '"}',
                encoding="utf-8",
            )
            with self.assertRaises(KeyLifecycleError):
                KeyRegistry(duplicate_top_level)
            self.assertIsNotNone(recomputed({"version": "pea-keyring/0.1", "keys": []}))

    def test_reload_picks_up_external_changes_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "keys.json"
            running = KeyRegistry(path)
            running.register_active(self.signer_a.verifier())
            other = KeyRegistry(path)
            other.rotate(self.signer_b.verifier())
            self.assertEqual(running.active_key_id, self.signer_a.key_id)  # stale in-memory view
            running.reload()
            self.assertEqual(running.active_key_id, self.signer_b.key_id)
            self.assertEqual(running.status(self.signer_a.key_id), "retired")

            good = path.read_bytes()
            path.unlink()
            with self.assertRaises(KeyLifecycleError):
                running.reload()
            self.assertEqual(running.active_key_id, self.signer_b.key_id)  # unchanged on failure
            path.write_bytes(b"{not json")
            with self.assertRaises(KeyLifecycleError):
                running.reload()
            self.assertEqual(running.active_key_id, self.signer_b.key_id)
            path.write_bytes(good)
            running.reload()
            self.assertEqual(running.active_key_id, self.signer_b.key_id)

            memory = KeyRegistry()
            memory.register_active(self.signer_c.verifier())
            memory.reload()  # path-less registry: no-op
            self.assertEqual(memory.active_key_id, self.signer_c.key_id)

    def test_write_failure_leaves_in_memory_state_unchanged_and_cleans_temp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "keys.json"
            registry = KeyRegistry(path)
            registry.register_active(self.signer_a.verifier())
            with patch("pea.keyring.os.replace", side_effect=OSError("simulated disk full")):
                with self.assertRaises(KeyLifecycleError):
                    registry.rotate(self.signer_b.verifier())
            self.assertEqual(registry.active_key_id, self.signer_a.key_id)
            self.assertIsNone(registry.status(self.signer_b.key_id))
            self.assertEqual(list(Path(tmp).glob("keys.json.*.tmp")), [])
            reloaded = KeyRegistry(path)
            self.assertEqual(reloaded.active_key_id, self.signer_a.key_id)
            self.assertIsNone(reloaded.status(self.signer_b.key_id))
            registry.rotate(self.signer_b.verifier())
            self.assertEqual(KeyRegistry(path).active_key_id, self.signer_b.key_id)


class GateKeyLifecycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.signer_a = Signer.generate()
        self.signer_b = Signer.generate()
        self.source = SyntheticSource(seed=13579)
        self.context = EvidenceContext(
            source_id="SYNTHETIC_TEST_SOURCE",
            acquisition_id="acq-key-lifecycle",
            configuration_id=CONFIG_ID,
            calibration_id=CALIBRATION_ID,
            controller_id="gate-key-lifecycle-test",
            firmware_digest=FIRMWARE_DIGEST,
            policy_version=POLICY,
        )
        self._bundle_counter = 0

    def _bundle(self, counter: int, signer: Signer, job_id: str = "job-A"):
        self._bundle_counter += 1
        batch = self.source.acquire(job_id, 2048)
        telemetry = normal_telemetry(
            batch,
            rng=random.Random(f"pea-key-lifecycle:{self._bundle_counter}:{counter}"),
            session_id="syn-session-key-lifecycle",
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
            key_id=signer.key_id,
        )
        return batch, health, record, sign_record(record, signer)

    def _new_gate(
        self,
        key_source: Verifier | KeyRegistry,
        *,
        ledger_path: Path | None = None,
        audit_path: Path | None = None,
        ledger_load_on_init: bool = True,
    ) -> ReleaseGate:
        ledger_file = ledger_path or (self.tmp / "ledger.json")
        audit_file = audit_path or (self.tmp / "audit.jsonl")
        return ReleaseGate(
            key_source,
            FreshnessLedger(ledger_file, load_on_init=ledger_load_on_init),
            approved_policy_version=POLICY,
            approved_configuration_ids={CONFIG_ID},
            approved_calibration_ids={CALIBRATION_ID},
            gate_id="gate-key-lifecycle-test",
            recovery_token=RECOVERY_TOKEN,
            audit_logger=AuditLogger(audit_file),
        )

    def _started_gate(self, key_source: Verifier | KeyRegistry, **kwargs) -> ReleaseGate:
        gate = self._new_gate(key_source, **kwargs)
        self.assertTrue(gate.self_check())
        return gate

    def test_gate_rotate_accepts_retired_and_new_bundles_and_audits_chain(self):
        registry = KeyRegistry()
        registry.register_active(self.signer_a.verifier())
        gate = self._started_gate(registry)
        first = self._bundle(1, self.signer_a)
        self.assertTrue(gate.authorize(*first, expected_job_id="job-A").accepted)
        self.assertEqual(gate.last_counter, 1)

        self.assertTrue(gate.rotate_key(self.signer_b.verifier()))
        self.assertEqual(registry.active_key_id, self.signer_b.key_id)
        self.assertEqual(registry.status(self.signer_a.key_id), "retired")
        self.assertEqual(gate.last_counter, 1)  # rotation does not reset freshness
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)

        retired_bundle = self._bundle(2, self.signer_a)
        accepted_retired = gate.authorize(*retired_bundle, expected_job_id="job-A")
        self.assertTrue(accepted_retired.accepted, accepted_retired.reasons)
        replay = gate.authorize(*first, expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("replayed_batch_id", replay.reasons)
        active_bundle = self._bundle(3, self.signer_b)
        accepted_active = gate.authorize(*active_bundle, expected_job_id="job-A")
        self.assertTrue(accepted_active.accepted, accepted_active.reasons)
        self.assertEqual(gate.last_counter, 3)

        logger = AuditLogger(self.tmp / "audit.jsonl")
        count, head = logger.verify()
        self.assertGreaterEqual(count, 7)
        self.assertEqual(len(head), 64)
        events = logger.read_events()
        self.assertIn("key_rotated", [event["event"] for event in events])
        rotated = [event for event in events if event["event"] == "key_rotated"][-1]
        self.assertEqual(rotated["previous_key_id"], self.signer_a.key_id)
        self.assertEqual(rotated["key_id"], self.signer_b.key_id)

    def test_gate_revoke_denies_rejects_without_consuming_and_survives_restart(self):
        keys_path = self.tmp / "keys.json"
        registry = KeyRegistry(keys_path)
        registry.register_active(self.signer_a.verifier())
        ledger_path = self.tmp / "ledger.json"
        audit_path = self.tmp / "audit.jsonl"
        gate = self._started_gate(registry, ledger_path=ledger_path, audit_path=audit_path)
        first = self._bundle(1, self.signer_a)
        self.assertTrue(gate.authorize(*first, expected_job_id="job-A").accepted)

        self.assertTrue(gate.revoke_key(self.signer_a.key_id))
        self.assertEqual(registry.status(self.signer_a.key_id), "revoked")
        denied_bundle = self._bundle(2, self.signer_a)
        denied = gate.authorize(*denied_bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("key_revoked",))
        self.assertEqual(gate.last_counter, 1)
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)

        self.assertTrue(gate.rotate_key(self.signer_b.verifier()))
        replacement = self._bundle(2, self.signer_b)
        accepted = gate.authorize(*replacement, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(gate.last_counter, 2)

        restarted_registry = KeyRegistry(keys_path)
        restarted = self._started_gate(
            restarted_registry, ledger_path=ledger_path, audit_path=audit_path
        )
        self.assertEqual(restarted_registry.status(self.signer_a.key_id), "revoked")
        self.assertEqual(restarted_registry.status(self.signer_b.key_id), "active")
        old_after_restart = self._bundle(3, self.signer_a)
        old_denied = restarted.authorize(*old_after_restart, expected_job_id="job-A")
        self.assertFalse(old_denied.accepted)
        self.assertEqual(old_denied.reasons, ("key_revoked",))
        self.assertEqual(restarted.last_counter, 2)
        new_after_restart = self._bundle(3, self.signer_b)
        self.assertTrue(restarted.authorize(*new_after_restart, expected_job_id="job-A").accepted)
        self.assertEqual(restarted.last_counter, 3)

    def test_gate_remove_key_denies_unavailable_without_consuming_state(self):
        registry = KeyRegistry.from_verifier(self.signer_a.verifier())
        gate = self._started_gate(registry)
        self.assertTrue(gate.remove_key(self.signer_a.key_id))
        self.assertEqual(registry.status(self.signer_a.key_id), "removed")
        bundle = self._bundle(1, self.signer_a)
        denied = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("key_unavailable",))
        self.assertEqual(gate.last_counter, 0)
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)

        self.assertTrue(gate.rotate_key(self.signer_b.verifier()))
        replacement = self._bundle(1, self.signer_b)
        self.assertTrue(gate.authorize(*replacement, expected_job_id="job-A").accepted)
        self.assertEqual(gate.last_counter, 1)
        events = AuditLogger(self.tmp / "audit.jsonl").read_events()
        names = [event["event"] for event in events]
        self.assertIn("key_removed", names)
        self.assertIn("key_rotated", names)

    def test_gate_self_check_faults_without_trusted_keys_and_recovers_after_new_key(self):
        registry = KeyRegistry.from_verifier(self.signer_a.verifier())
        gate = self._started_gate(registry)
        self.assertTrue(gate.revoke_key(self.signer_a.key_id))
        self.assertEqual(gate.reset(), GateState.BOOT)
        self.assertFalse(gate.self_check())
        self.assertEqual(gate.state, GateState.FAULT)
        self.assertFalse(gate.recover(RECOVERY_TOKEN))  # still no trusted key
        self.assertEqual(gate.state, GateState.FAULT)
        fault_events = [event for event in AuditLogger(self.tmp / "audit.jsonl").read_events() if event["event"] == "fault"]
        self.assertTrue(any(event.get("reason") == "no_trusted_keys" for event in fault_events))

        # Direct registry rotation while the gate is faulted; then authorised recovery.
        registry.rotate(self.signer_b.verifier())
        self.assertTrue(gate.recover(RECOVERY_TOKEN))
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)
        bundle = self._bundle(1, self.signer_b)
        decision = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertTrue(decision.accepted, decision.reasons)

        empty_gate = self._new_gate(
            KeyRegistry(), ledger_path=self.tmp / "empty-ledger.json", audit_path=self.tmp / "empty-audit.jsonl"
        )
        self.assertFalse(empty_gate.self_check())
        self.assertEqual(empty_gate.state, GateState.FAULT)

    def test_gate_refuses_key_changes_in_fault_and_rejects_invalid_arguments(self):
        registry = KeyRegistry.from_verifier(self.signer_a.verifier())
        gate = self._started_gate(registry)
        bundle = self._bundle(1, self.signer_a)
        with patch.object(gate._ledger, "is_fresh", side_effect=RuntimeError("boom")):
            faulted = gate.authorize(*bundle, expected_job_id="job-A")
        self.assertEqual(faulted.reasons, ("internal_error",))
        self.assertEqual(gate.state, GateState.FAULT)
        self.assertFalse(gate.rotate_key(self.signer_b.verifier()))
        self.assertFalse(gate.revoke_key(self.signer_a.key_id))
        self.assertFalse(gate.remove_key(self.signer_a.key_id))
        self.assertEqual(registry.active_key_id, self.signer_a.key_id)
        self.assertEqual(registry.status(self.signer_a.key_id), "active")
        self.assertTrue(gate.recover(RECOVERY_TOKEN))
        self.assertTrue(gate.rotate_key(self.signer_b.verifier()))

        with self.assertRaises(TypeError):
            gate.rotate_key("not-a-verifier")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            gate.revoke_key("")
        with self.assertRaises(ValueError):
            gate.remove_key(None)  # type: ignore[arg-type]
        self.assertFalse(gate.rotate_key(self.signer_b.verifier()))  # already known
        self.assertFalse(gate.revoke_key("0" * 16))
        self.assertFalse(gate.remove_key("0" * 16))
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)
        self.assertTrue(gate.authorize(*self._bundle(1, self.signer_b), expected_job_id="job-A").accepted)
        events = AuditLogger(self.tmp / "audit.jsonl").read_events()
        names = [event["event"] for event in events]
        self.assertIn("key_change_refused_fault_state", names)
        self.assertIn("key_change_rejected", names)

    def test_gate_reloads_persistent_registry_on_self_check_and_recover(self):
        keys_path = self.tmp / "keys-reload.json"
        registry = KeyRegistry(keys_path)
        registry.register_active(self.signer_a.verifier())
        ledger_path = self.tmp / "ledger-reload.json"
        audit_path = self.tmp / "audit-reload.jsonl"
        gate = self._started_gate(registry, ledger_path=ledger_path, audit_path=audit_path)

        # Another process (or an operator tool) rotates the on-disk registry.
        external = KeyRegistry(keys_path)
        external.rotate(self.signer_b.verifier())
        self.assertEqual(registry.active_key_id, self.signer_a.key_id)  # not reloaded yet
        self.assertEqual(gate.reset(), GateState.BOOT)
        self.assertTrue(gate.self_check())
        self.assertEqual(registry.active_key_id, self.signer_b.key_id)
        self.assertEqual(registry.status(self.signer_a.key_id), "retired")

        retired = self._bundle(1, self.signer_a)
        accepted_retired = gate.authorize(*retired, expected_job_id="job-A")
        self.assertTrue(accepted_retired.accepted, accepted_retired.reasons)
        active = self._bundle(2, self.signer_b)
        accepted_active = gate.authorize(*active, expected_job_id="job-A")
        self.assertTrue(accepted_active.accepted, accepted_active.reasons)
        self.assertEqual(gate.last_counter, 2)

        # A corrupt key registry at boot faults the gate; recover needs the file repaired.
        saved = keys_path.read_bytes()
        keys_path.write_text("{corrupt", encoding="utf-8")
        self.assertEqual(gate.reset(), GateState.BOOT)
        self.assertFalse(gate.self_check())
        self.assertEqual(gate.state, GateState.FAULT)
        self.assertFalse(gate.recover(RECOVERY_TOKEN))
        self.assertEqual(gate.state, GateState.FAULT)
        self.assertEqual(registry.active_key_id, self.signer_b.key_id)  # memory held on failure
        fault_events = [
            event for event in AuditLogger(audit_path).read_events() if event["event"] == "fault"
        ]
        self.assertTrue(any(event.get("reason") == "key_registry_unavailable" for event in fault_events))

        keys_path.write_bytes(saved)
        self.assertTrue(gate.recover(RECOVERY_TOKEN))
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)
        third = self._bundle(3, self.signer_b)
        accepted_third = gate.authorize(*third, expected_job_id="job-A")
        self.assertTrue(accepted_third.accepted, accepted_third.reasons)
        self.assertEqual(gate.last_counter, 3)

    def test_retired_key_remains_trusted_when_active_key_is_revoked(self):
        registry = KeyRegistry.from_verifier(self.signer_a.verifier())
        gate = self._started_gate(registry)
        self.assertTrue(gate.rotate_key(self.signer_b.verifier()))
        self.assertTrue(gate.revoke_key(self.signer_b.key_id))
        self.assertIsNone(registry.active_key_id)
        self.assertEqual(registry.trusted_key_ids, (self.signer_a.key_id,))
        self.assertEqual(registry.status(self.signer_b.key_id), "revoked")

        denied_bundle = self._bundle(1, self.signer_b)
        denied = gate.authorize(*denied_bundle, expected_job_id="job-A")
        self.assertFalse(denied.accepted)
        self.assertEqual(denied.reasons, ("key_revoked",))
        self.assertEqual(gate.last_counter, 0)

        self.assertEqual(gate.reset(), GateState.BOOT)
        self.assertTrue(gate.self_check())  # one trusted retired key is enough to verify
        retired_bundle = self._bundle(1, self.signer_a)
        accepted = gate.authorize(*retired_bundle, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(gate.last_counter, 1)

        signer_c = Signer.generate()
        self.assertTrue(gate.rotate_key(signer_c.verifier()))  # no active key existed
        replacement = self._bundle(2, signer_c)
        self.assertTrue(gate.authorize(*replacement, expected_job_id="job-A").accepted)
        rotated = [
            event
            for event in AuditLogger(self.tmp / "audit.jsonl").read_events()
            if event["event"] == "key_rotated"
        ][-1]
        self.assertIsNone(rotated["previous_key_id"])
        self.assertEqual(rotated["key_id"], signer_c.key_id)

    def test_gate_constructor_rejects_non_key_objects(self):
        with self.assertRaises(TypeError):
            self._new_gate("not-a-verifier")  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            self._new_gate(None)  # type: ignore[arg-type]

    def test_consumer_shares_registry_and_rejects_revoked_then_removed_key(self):
        registry = KeyRegistry.from_verifier(self.signer_a.verifier())
        gate = self._started_gate(registry)
        consumer = MockVerifiedConsumer(registry, POLICY)
        self.assertIs(consumer._keys, registry)

        first = self._bundle(1, self.signer_a)
        release_a = gate.authorize(*first, expected_job_id="job-A").release
        self.assertEqual(consumer.submit(release_a, expected_job_id="job-A")["status"], "SUBMITTED")

        self.assertTrue(gate.revoke_key(self.signer_a.key_id))
        revoked = consumer.submit(release_a, expected_job_id="job-A")
        self.assertEqual(revoked["status"], "REJECTED")
        self.assertEqual(revoked["reasons"], ["key_revoked"])

        self.assertTrue(gate.rotate_key(self.signer_b.verifier()))
        second = self._bundle(2, self.signer_b)
        release_b = gate.authorize(*second, expected_job_id="job-A").release
        self.assertEqual(consumer.submit(release_b, expected_job_id="job-A")["status"], "SUBMITTED")

        self.assertTrue(gate.remove_key(self.signer_b.key_id))
        removed = consumer.submit(release_b, expected_job_id="job-A")
        self.assertEqual(removed["status"], "REJECTED")
        self.assertEqual(removed["reasons"], ["key_unavailable"])

        with self.assertRaises(TypeError):
            MockVerifiedConsumer("not-a-verifier", POLICY)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
