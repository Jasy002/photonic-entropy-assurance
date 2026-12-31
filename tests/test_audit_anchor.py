"""Tests for signed audit/ledger checkpoints, gate anchoring and operator key loading."""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

import run_audit_checkpoint  # noqa: E402
from pea.audit import GENESIS_HASH, AuditIntegrityError, AuditLogger  # noqa: E402
from pea.checkpoint import (  # noqa: E402
    CHECKPOINT_VERSION,
    CheckpointError,
    load_checkpoint,
    sign_checkpoint,
    verify_anchor,
    verify_anchor_file,
    verify_checkpoint,
    write_checkpoint,
)
from pea.faults import normal_telemetry  # noqa: E402
from pea.gate import GateState, ReleaseGate  # noqa: E402
from pea.health_policy import assess_health  # noqa: E402
from pea.keycustody import (  # noqa: E402
    KeyCustodyError,
    load_signer_from_env,
    load_signer_from_file,
    load_verifier_from_env,
    load_verifier_from_file,
)
from pea.keys import Signer  # noqa: E402
from pea.ledger import FreshnessLedger, LedgerError  # noqa: E402
from pea.protocol import EvidenceContext, build_evidence_record, sign_record  # noqa: E402
from pea.source import SyntheticSource  # noqa: E402

POLICY = "demo-v1"
CONFIG_ID = "synthetic-config-001"
CALIBRATION_ID = "synthetic-calibration-001"
RECOVERY_TOKEN = b"audit-anchor-test-token"
FIRMWARE_DIGEST = hashlib.sha256(b"audit-anchor-firmware-v0.3").digest()
EV1 = "11" * 16
EV2 = "22" * 16
EV3 = "33" * 16


def _checkpoint(signer: Signer, count: int, head: str, ledger: FreshnessLedger | None = None, **extra) -> dict:
    if ledger is None:
        return sign_checkpoint(signer, audit_record_count=count, audit_head_hash=head, **extra)
    return sign_checkpoint(
        signer,
        audit_record_count=count,
        audit_head_hash=head,
        ledger_last_counter=ledger.last_counter,
        ledger_integrity_sha256=ledger.integrity_checksum,
        **extra,
    )


class CheckpointUnitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.signer = Signer.generate()
        self.verifier = self.signer.verifier()

    def test_sign_and_verify_roundtrip_and_deterministic_signature(self):
        first = sign_checkpoint(
            self.signer,
            audit_record_count=3,
            audit_head_hash="ab" * 32,
            ledger_last_counter=2,
            ledger_integrity_sha256="cd" * 32,
            created_utc="2026-12-31T00:00:00.000+00:00",
        )
        second = sign_checkpoint(
            self.signer,
            audit_record_count=3,
            audit_head_hash="ab" * 32,
            ledger_last_counter=2,
            ledger_integrity_sha256="cd" * 32,
            created_utc="2026-12-31T00:00:00.000+00:00",
        )
        self.assertEqual(first, second)
        self.assertEqual(first["format"], CHECKPOINT_VERSION)
        self.assertEqual(first["key_id"], self.signer.key_id)
        self.assertEqual(len(first["signature"]), 128)
        payload = verify_checkpoint(first, self.verifier)
        self.assertEqual(payload, first["payload"])
        self.assertEqual(payload["audit_record_count"], 3)
        self.assertEqual(payload["ledger_last_counter"], 2)
        self.assertEqual(payload["audit_chain_version"], "pea-audit-chain/0.1")

    def test_default_timestamp_and_no_ledger_payload(self):
        doc = sign_checkpoint(self.signer, audit_record_count=0, audit_head_hash=GENESIS_HASH)
        payload = verify_checkpoint(doc, self.verifier)
        self.assertNotIn("ledger_last_counter", payload)
        self.assertNotIn("ledger_integrity_sha256", payload)
        self.assertTrue(payload["created_utc"])

    def test_sign_rejects_invalid_arguments(self):
        cases = [
            (None, 0, GENESIS_HASH, {}),
            (self.signer, -1, GENESIS_HASH, {}),
            (self.signer, True, GENESIS_HASH, {}),
            (self.signer, "1", GENESIS_HASH, {}),
            (self.signer, 0, "0" * 63, {}),
            (self.signer, 0, "A" * 64, {}),
            (self.signer, 1, "zz" * 32, {}),
            (self.signer, 0, "ab" * 32, {}),
            (self.signer, 1, "ab" * 32, {"ledger_last_counter": 0}),
            (self.signer, 1, "ab" * 32, {"ledger_integrity_sha256": "cd" * 32}),
            (self.signer, 1, "ab" * 32, {"ledger_last_counter": -1, "ledger_integrity_sha256": "cd" * 32}),
            (self.signer, 1, "ab" * 32, {"ledger_last_counter": True, "ledger_integrity_sha256": "cd" * 32}),
            (self.signer, 1, "ab" * 32, {"ledger_last_counter": 0, "ledger_integrity_sha256": "short"}),
            (self.signer, 1, "ab" * 32, {"created_utc": ""}),
            (self.signer, 1, "ab" * 32, {"created_utc": 123}),
        ]
        for signer, count, head, extra in cases:
            with self.subTest(count=count, head=head[:8], extra=extra):
                with self.assertRaises((ValueError, TypeError)):
                    sign_checkpoint(signer, audit_record_count=count, audit_head_hash=head, **extra)

    def test_verify_rejects_tampering_and_wrong_keys(self):
        doc = sign_checkpoint(self.signer, audit_record_count=2, audit_head_hash="ab" * 32)
        self.assertEqual(verify_checkpoint(doc, self.verifier)["audit_record_count"], 2)

        tampered = copy.deepcopy(doc)
        tampered["payload"]["audit_record_count"] = 1
        with self.assertRaises(CheckpointError) as caught:
            verify_checkpoint(tampered, self.verifier)
        self.assertIn("checkpoint_signature_invalid", str(caught.exception))

        tampered = copy.deepcopy(doc)
        tampered["payload"]["extra"] = "x"
        with self.assertRaises(CheckpointError) as caught:
            verify_checkpoint(tampered, self.verifier)
        self.assertIn("checkpoint_malformed_payload", str(caught.exception))

        tampered = copy.deepcopy(doc)
        tampered["signature"] = ("0" if tampered["signature"][0] != "0" else "1") + tampered["signature"][1:]
        with self.assertRaises(CheckpointError) as caught:
            verify_checkpoint(tampered, self.verifier)
        self.assertIn("checkpoint_signature_invalid", str(caught.exception))

        other = Signer.generate()
        with self.assertRaises(CheckpointError) as caught:
            verify_checkpoint(doc, other.verifier())
        self.assertIn("checkpoint_key_id_mismatch", str(caught.exception))

        forged = copy.deepcopy(doc)
        forged["key_id"] = other.key_id  # right key id, signature made by the wrong key
        with self.assertRaises(CheckpointError) as caught:
            verify_checkpoint(forged, other.verifier())
        self.assertIn("checkpoint_signature_invalid", str(caught.exception))

        with self.assertRaises(TypeError):
            verify_checkpoint(doc, "not-a-verifier")  # type: ignore[arg-type]

    def test_verify_rejects_malformed_documents(self):
        base = sign_checkpoint(
            self.signer,
            audit_record_count=1,
            audit_head_hash="ab" * 32,
            ledger_last_counter=0,
            ledger_integrity_sha256="cd" * 32,
            created_utc="2026-12-31T00:00:00.000+00:00",
        )
        mutations = []

        def add(mutator):
            doc = copy.deepcopy(base)
            mutator(doc)
            mutations.append(doc)

        doc = copy.deepcopy(base)
        doc["payload"] = []
        mutations.append(doc)
        add(lambda d: d.update(format="pea-audit-checkpoint/9.9"))
        add(lambda d: d.pop("key_id"))
        add(lambda d: d.update(extra=1))
        add(lambda d: d["payload"].pop("audit_head_hash"))
        add(lambda d: d["payload"].update(audit_chain_version="pea-audit-chain/9.9"))
        add(lambda d: d["payload"].update(audit_record_count=True))
        add(lambda d: d["payload"].update(audit_record_count=-1))
        add(lambda d: d["payload"].update(audit_head_hash="AB" * 32))
        add(lambda d: d["payload"].update(created_utc=""))
        add(lambda d: d["payload"].pop("ledger_integrity_sha256"))
        add(lambda d: d["payload"].update(ledger_last_counter=-1))
        add(lambda d: d["payload"].update(ledger_integrity_sha256="not-hex"))
        add(lambda d: d.update(signature="zz" * 64))
        add(lambda d: d.update(signature="ab" * 63))
        add(lambda d: d.update(key_id=123))
        doc = copy.deepcopy(base)
        doc["payload"]["audit_record_count"] = 0
        doc["payload"]["audit_head_hash"] = "ab" * 32
        mutations.append(doc)
        for index, bad in enumerate([None, [], "doc", 3] + mutations):
            with self.subTest(index=index):
                with self.assertRaises(CheckpointError):
                    verify_checkpoint(bad, self.verifier)

    def test_load_and_write_checkpoint_and_atomic_failure(self):
        path = self.tmp / "anchor" / "checkpoint.json"
        doc = sign_checkpoint(self.signer, audit_record_count=0, audit_head_hash=GENESIS_HASH)
        write_checkpoint(path, doc)
        self.assertEqual(load_checkpoint(path), doc)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), doc)

        raw_duplicate = '{"format":"a","format":"b"}'
        path.write_text(raw_duplicate, encoding="utf-8")
        with self.assertRaises(CheckpointError) as caught:
            load_checkpoint(path)
        self.assertIn("checkpoint_malformed_json", str(caught.exception))
        for raw in ("not json", "[1,2]", '"text"'):
            path.write_text(raw, encoding="utf-8")
            with self.assertRaises(CheckpointError):
                load_checkpoint(path)
        with self.assertRaises(CheckpointError):
            load_checkpoint(self.tmp / "missing.json")
        self.assertEqual(list(path.parent.glob("*.tmp")), [])

        other = sign_checkpoint(self.signer, audit_record_count=1, audit_head_hash="ab" * 32)
        write_checkpoint(path, other)
        with patch("pea.checkpoint.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(CheckpointError) as caught:
                write_checkpoint(path, doc)
        self.assertIn("checkpoint_write_failed", str(caught.exception))
        self.assertEqual(load_checkpoint(path), other)  # previous checkpoint intact
        self.assertEqual(list(path.parent.glob("*.tmp")), [])
        with self.assertRaises(CheckpointError):
            write_checkpoint(path, "not-a-dict")  # type: ignore[arg-type]

    def test_verify_anchor_detects_rollback_and_divergence(self):
        audit_path = self.tmp / "audit.jsonl"
        logger = AuditLogger(audit_path)
        for name in ("one", "two", "three", "four"):
            logger.log(name)
        count, head = logger.verify()
        doc = sign_checkpoint(self.signer, audit_record_count=count, audit_head_hash=head)

        # Chain extended beyond the anchor is accepted.
        logger.log("five")
        payload = verify_anchor(doc, self.verifier, audit=AuditLogger(audit_path))
        self.assertEqual(payload["audit_record_count"], count)

        lines = audit_path.read_text(encoding="utf-8").splitlines()
        audit_path.write_text("\n".join(lines[:3]) + "\n", encoding="utf-8")
        with self.assertRaises(CheckpointError) as caught:
            verify_anchor(doc, self.verifier, audit=AuditLogger(audit_path))
        self.assertIn("audit_rollback_detected", str(caught.exception))

        # Valid rewritten chain of the same length but different anchored record.
        audit_path.write_text("\n".join(lines[:3]) + "\n", encoding="utf-8")
        AuditLogger(audit_path).log("substituted")
        self.assertEqual(AuditLogger(audit_path).verify()[0], count)
        with self.assertRaises(CheckpointError) as caught:
            verify_anchor(doc, self.verifier, audit=AuditLogger(audit_path))
        self.assertIn("audit_anchor_mismatch", str(caught.exception))

        # Empty anchor is a valid prefix of an empty or non-empty chain.
        empty_doc = sign_checkpoint(self.signer, audit_record_count=0, audit_head_hash=GENESIS_HASH)
        with tempfile.TemporaryDirectory() as other_tmp:
            empty_logger = AuditLogger(Path(other_tmp) / "empty.jsonl")
            self.assertEqual(verify_anchor(empty_doc, self.verifier, audit=empty_logger)["audit_record_count"], 0)
            empty_logger.log("first")
            self.assertEqual(verify_anchor(empty_doc, self.verifier, audit=empty_logger)["audit_record_count"], 0)

        # A broken chain surfaces as AuditIntegrityError, not as a valid anchor.
        audit_path.write_text("\n".join(lines[:2]) + "\n" + '{"broken":true}\n', encoding="utf-8")
        with self.assertRaises(AuditIntegrityError):
            verify_anchor(doc, self.verifier, audit=AuditLogger(audit_path))
        with self.assertRaises(TypeError):
            verify_anchor(doc, self.verifier, audit="not-a-logger")  # type: ignore[arg-type]

    def test_verify_anchor_binds_ledger_state(self):
        audit_path = self.tmp / "audit.jsonl"
        audit = AuditLogger(audit_path)
        audit.log("released")
        ledger = FreshnessLedger(self.tmp / "ledger.json")
        ledger.commit(1, batch_id="batch-1", evidence_id_hex=EV1)
        doc = _checkpoint(self.signer, 1, audit.verify()[1], ledger)

        self.assertEqual(verify_anchor(doc, self.verifier, audit=audit, ledger=ledger)["ledger_last_counter"], 1)

        # Ledger advanced beyond the anchored counter is accepted.
        ledger.commit(2, batch_id="batch-2", evidence_id_hex=EV2)
        verify_anchor(doc, self.verifier, audit=audit, ledger=ledger)

        # Ledger below the anchored counter is rollback; equal counter with different checksum is mismatch.
        fresh = FreshnessLedger(self.tmp / "fresh.json")
        with self.assertRaises(CheckpointError) as caught:
            verify_anchor(doc, self.verifier, audit=audit, ledger=fresh)
        self.assertIn("ledger_rollback_detected", str(caught.exception))

        alternate = FreshnessLedger(self.tmp / "alternate.json")
        alternate.commit(1, batch_id="other-batch", evidence_id_hex=EV3)
        with self.assertRaises(CheckpointError) as caught:
            verify_anchor(doc, self.verifier, audit=audit, ledger=alternate)
        self.assertIn("ledger_anchor_mismatch", str(caught.exception))

        with self.assertRaises(CheckpointError) as caught:
            verify_anchor(doc, self.verifier, audit=audit)
        self.assertIn("ledger_required_for_checkpoint", str(caught.exception))

        unloaded = FreshnessLedger(self.tmp / "ledger.json", load_on_init=False)
        with self.assertRaises(CheckpointError) as caught:
            verify_anchor(doc, self.verifier, audit=audit, ledger=unloaded)
        self.assertIn("ledger_not_loaded", str(caught.exception))

        # A checkpoint without ledger fields ignores the ledger argument.
        unbound = sign_checkpoint(self.signer, audit_record_count=1, audit_head_hash=audit.verify()[1])
        verify_anchor(unbound, self.verifier, audit=audit)
        verify_anchor(unbound, self.verifier, audit=audit, ledger=fresh)
        with self.assertRaises(TypeError):
            verify_anchor(doc, self.verifier, audit=audit, ledger="not-a-ledger")  # type: ignore[arg-type]

    def test_ledger_integrity_checksum_property(self):
        path = self.tmp / "ledger.json"
        ledger = FreshnessLedger(path)
        initial = ledger.integrity_checksum
        self.assertEqual(len(initial), 64)
        with self.assertRaises(LedgerError):
            FreshnessLedger(path, load_on_init=False).integrity_checksum
        ledger.commit(1, batch_id="batch-1", evidence_id_hex=EV1)
        self.assertNotEqual(ledger.integrity_checksum, initial)
        self.assertEqual(FreshnessLedger(path).integrity_checksum, ledger.integrity_checksum)

    def test_verify_anchor_file_loading(self):
        audit_path = self.tmp / "audit.jsonl"
        audit = AuditLogger(audit_path)
        audit.log("first")
        ledger = FreshnessLedger(self.tmp / "ledger.json")
        doc = _checkpoint(self.signer, 1, audit.verify()[1], ledger)
        path = self.tmp / "checkpoint.json"
        write_checkpoint(path, doc)
        self.assertEqual(verify_anchor_file(path, self.verifier, audit=audit, ledger=ledger)["audit_record_count"], 1)
        with self.assertRaises(CheckpointError):
            verify_anchor_file(self.tmp / "missing-anchor.json", self.verifier, audit=audit, ledger=ledger)


class AnchorGateIntegrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.ledger_path = self.tmp / "ledger.json"
        self.audit_path = self.tmp / "audit.jsonl"
        self.anchor_path = self.tmp / "audit.checkpoint.json"
        self.signer = Signer.generate()
        self.anchor_signer = Signer.generate()
        self.source = SyntheticSource(seed=86421)
        self.context = EvidenceContext(
            source_id="SYNTHETIC_TEST_SOURCE",
            acquisition_id="acq-audit-anchor",
            configuration_id=CONFIG_ID,
            calibration_id=CALIBRATION_ID,
            controller_id="gate-audit-anchor-test",
            firmware_digest=FIRMWARE_DIGEST,
            policy_version=POLICY,
        )

    def _new_gate(self, *, anchor: bool = False, anchor_verifier=None, load_on_init: bool = True) -> ReleaseGate:
        kwargs = {}
        if anchor:
            kwargs["audit_anchor_path"] = self.anchor_path
            kwargs["audit_anchor_verifier"] = anchor_verifier or self.anchor_signer.verifier()
        return ReleaseGate(
            self.signer.verifier(),
            FreshnessLedger(self.ledger_path, load_on_init=load_on_init),
            approved_policy_version=POLICY,
            approved_configuration_ids={CONFIG_ID},
            approved_calibration_ids={CALIBRATION_ID},
            gate_id="gate-audit-anchor-test",
            recovery_token=RECOVERY_TOKEN,
            audit_logger=AuditLogger(self.audit_path),
            **kwargs,
        )

    def _bundle(self, counter: int):
        batch = self.source.acquire("job-A", 2048)
        telemetry = normal_telemetry(
            batch,
            rng=random.Random(f"pea-anchor-test:{counter}:{batch.batch_id}"),
            session_id="syn-session-anchor",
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

    def _write_anchor(self, *, ledger_bound: bool = True, signer: Signer | None = None) -> dict:
        audit = AuditLogger(self.audit_path)
        events = audit.read_events()
        count = len(events)
        head = events[-1]["entry_hash"] if events else GENESIS_HASH
        ledger = FreshnessLedger(self.ledger_path, create_if_missing=False) if ledger_bound else None
        doc = _checkpoint(signer or self.anchor_signer, count, head, ledger)
        write_checkpoint(self.anchor_path, doc)
        return doc

    def _fault_reasons(self) -> list[str]:
        events = AuditLogger(self.audit_path).read_events()
        return [event.get("reason", "") for event in events if event.get("event") == "fault"]

    def _checkpoint_file_bytes(self) -> bytes:
        return self.anchor_path.read_bytes()

    def test_constructor_validates_anchor_arguments(self):
        ledger = FreshnessLedger(self.ledger_path)
        base = dict(
            approved_policy_version=POLICY,
            approved_configuration_ids={CONFIG_ID},
            approved_calibration_ids={CALIBRATION_ID},
        )
        with self.assertRaises(ValueError):
            ReleaseGate(self.signer.verifier(), ledger, audit_anchor_path=self.anchor_path, **base)
        with self.assertRaises(ValueError):
            ReleaseGate(self.signer.verifier(), ledger, audit_anchor_verifier=self.anchor_signer.verifier(), **base)
        with self.assertRaises(ValueError):
            ReleaseGate(
                self.signer.verifier(), ledger, audit_anchor_path="", audit_anchor_verifier=self.anchor_signer.verifier(), **base
            )
        with self.assertRaises(TypeError):
            ReleaseGate(
                self.signer.verifier(),
                ledger,
                audit_anchor_path=self.anchor_path,
                audit_anchor_verifier=self.anchor_signer,  # type: ignore[arg-type]
                **base,
            )
        gate = ReleaseGate(
            self.signer.verifier(),
            ledger,
            audit_anchor_path=self.anchor_path,
            audit_anchor_verifier=self.anchor_signer.verifier(),
            **base,
        )
        self.assertEqual(gate.audit_anchor_path, self.anchor_path)
        self.assertIsNone(ReleaseGate(self.signer.verifier(), ledger, **base).audit_anchor_path)

    def test_missing_corrupt_or_wrong_key_anchor_faults_and_repair_allows_recovery(self):
        gate = self._new_gate(anchor=True)
        self.assertFalse(gate.self_check())  # anchor file does not exist yet
        self.assertEqual(gate.state, GateState.FAULT)
        self.assertEqual(self._fault_reasons()[-1], "audit_anchor_failure")
        self.assertFalse(gate.recover(RECOVERY_TOKEN))  # still missing
        self.assertEqual(gate.state, GateState.FAULT)
        bundle = self._bundle(1)
        self.assertEqual(gate.authorize(*bundle, expected_job_id="job-A").reasons, ("gate_faulted",))
        self.assertFalse(self.ledger_path.exists() and gate.last_counter != 0)

        # Provision the checkpoint over the current (failed-boot) state, then recover.
        self._write_anchor()
        self.assertTrue(gate.recover(RECOVERY_TOKEN))
        self.assertEqual(gate.state, GateState.WAIT_REQUEST)
        self.assertTrue(gate.authorize(*bundle, expected_job_id="job-A").accepted)

        # Corrupt checkpoint file -> fresh gate faults and cannot recover until restored.
        saved_anchor = self._checkpoint_file_bytes()
        self.anchor_path.write_text("{corrupt", encoding="utf-8")
        boot = self._new_gate(anchor=True, load_on_init=False)
        self.assertFalse(boot.self_check())
        self.assertEqual(boot.state, GateState.FAULT)
        self.assertEqual(self._fault_reasons()[-1], "audit_anchor_failure")
        self.assertFalse(boot.recover(RECOVERY_TOKEN))
        self.anchor_path.write_bytes(saved_anchor)
        self.assertTrue(boot.recover(RECOVERY_TOKEN))

        # Valid anchor signed by another key -> key-id mismatch, recovery refused.
        wrong_key = self.anchor_signer.verifier()
        self._write_anchor(signer=Signer.generate())
        wrong_gate = self._new_gate(anchor=True, anchor_verifier=wrong_key, load_on_init=False)
        self.assertFalse(wrong_gate.self_check())
        self.assertEqual(wrong_gate.state, GateState.FAULT)
        self.assertFalse(wrong_gate.recover(RECOVERY_TOKEN))
        event = AuditLogger(self.audit_path).read_events()[-1]
        self.assertEqual(event["event"], "fault")
        self.assertEqual(event["reason"], "audit_anchor_failure")

    def test_tampered_chain_still_reports_audit_integrity_first(self):
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        self._write_anchor()
        original = self.audit_path.read_bytes()
        lines = original.decode("utf-8").splitlines()
        record = json.loads(lines[0])
        record["event"] = "tampered"
        lines[0] = json.dumps(record, sort_keys=True, separators=(",", ":"))
        self.audit_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        boot = self._new_gate(anchor=True, load_on_init=False)
        # The chain cannot be appended to while tampered, so capture the in-memory
        # fault reasons instead of reading them back from the audit file.
        with patch.object(boot, "_fault", wraps=boot._fault) as faults:
            self.assertFalse(boot.self_check())
            self.assertFalse(boot.recover(RECOVERY_TOKEN))
        reasons = [call.args[0] if call.args else call.kwargs.get("reason") for call in faults.call_args_list]
        self.assertEqual(reasons, ["audit_integrity_failure", "audit_integrity_failure"])
        self.assertNotIn("audit_anchor_failure", reasons)
        self.audit_path.write_bytes(original)
        self.assertTrue(boot.recover(RECOVERY_TOKEN))

    def test_audit_truncation_below_anchor_is_detected_and_restore_recovers(self):
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        self.assertTrue(gate.authorize(*self._bundle(1), expected_job_id="job-A").accepted)
        anchor_doc = self._write_anchor()
        anchored_count = anchor_doc["payload"]["audit_record_count"]
        anchored = self._new_gate(anchor=True)
        self.assertTrue(anchored.self_check())
        self.assertTrue(anchored.authorize(*self._bundle(2), expected_job_id="job-A").accepted)
        full_audit = self.audit_path.read_bytes()
        full_ledger = self.ledger_path.read_bytes()
        lines = full_audit.decode("utf-8").splitlines()
        self.assertGreater(len(lines), anchored_count)
        self.assertGreaterEqual(anchored_count, 2)

        # Roll the audit chain back to a short valid prefix at least two records below the
        # anchored position (the gate appends "self_check_started" before checking the anchor,
        # so a one-record rollback surfaces as a hash mismatch rather than a count shortfall).
        self.audit_path.write_text("\n".join(lines[: anchored_count - 2]) + "\n", encoding="utf-8")
        boot = self._new_gate(anchor=True, load_on_init=False)
        self.assertFalse(boot.self_check())
        self.assertEqual(boot.state, GateState.FAULT)
        fault = AuditLogger(self.audit_path).read_events()[-1]
        self.assertEqual((fault["event"], fault["reason"]), ("fault", "audit_anchor_failure"))
        self.assertIn("audit_rollback_detected", fault["detail"])
        self.assertFalse(boot.recover(RECOVERY_TOKEN))
        bundle3 = self._bundle(3)
        self.assertEqual(boot.authorize(*bundle3, expected_job_id="job-A").reasons, ("gate_faulted",))

        # A valid rewritten chain reaching the anchored length with a different head is also rejected.
        self.audit_path.write_text("\n".join(lines[: anchored_count - 1]) + "\n", encoding="utf-8")
        AuditLogger(self.audit_path).log("substituted")
        self.assertEqual(AuditLogger(self.audit_path).verify()[0], anchored_count)
        mismatch = self._new_gate(anchor=True, load_on_init=False)
        self.assertFalse(mismatch.self_check())
        self.assertEqual(mismatch.state, GateState.FAULT)
        fault = AuditLogger(self.audit_path).read_events()[-1]
        self.assertEqual((fault["event"], fault["reason"]), ("fault", "audit_anchor_failure"))
        self.assertIn("audit_anchor_mismatch", fault["detail"])
        self.assertFalse(mismatch.recover(RECOVERY_TOKEN))

        # Restoring the original audit file allows token recovery; ledger freshness was untouched.
        self.audit_path.write_bytes(full_audit)
        self.assertTrue(boot.recover(RECOVERY_TOKEN))
        self.assertEqual(self.ledger_path.read_bytes(), full_ledger)
        self.assertEqual(boot.last_counter, 2)
        replay = boot.authorize(*self._bundle(2), expected_job_id="job-A")
        self.assertFalse(replay.accepted)
        self.assertIn("stale_or_replayed_counter", replay.reasons)
        fresh = self._bundle(3)
        accepted = boot.authorize(*fresh, expected_job_id="job-A")
        self.assertTrue(accepted.accepted, accepted.reasons)
        self.assertEqual(boot.last_counter, 3)

    def test_ledger_rollback_or_checksum_mismatch_at_anchor_counter_faults(self):
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        initial_ledger = self.ledger_path.read_bytes()  # counter 0
        self.assertTrue(gate.authorize(*self._bundle(1), expected_job_id="job-A").accepted)
        self._write_anchor()
        anchored = self._new_gate(anchor=True)
        self.assertTrue(anchored.self_check())
        self.assertTrue(anchored.authorize(*self._bundle(2), expected_job_id="job-A").accepted)
        ledger_at_counter_2 = self.ledger_path.read_bytes()

        # Roll the ledger back below the anchored counter: audit chain still extends the anchor.
        self.ledger_path.write_bytes(initial_ledger)
        boot = self._new_gate(anchor=True, load_on_init=False)
        self.assertFalse(boot.self_check())
        self.assertEqual(boot.state, GateState.FAULT)
        fault = AuditLogger(self.audit_path).read_events()[-1]
        self.assertEqual((fault["event"], fault["reason"]), ("fault", "audit_anchor_failure"))
        self.assertIn("ledger_rollback_detected", fault["detail"])
        self.assertFalse(boot.recover(RECOVERY_TOKEN))
        self.ledger_path.write_bytes(ledger_at_counter_2)
        self.assertTrue(boot.recover(RECOVERY_TOKEN))
        self.assertEqual(boot.last_counter, 2)

        # A valid alternate ledger with the anchored counter but a different checksum is a mismatch.
        alternate = FreshnessLedger(self.tmp / "alternate-ledger.json")
        alternate.commit(1, batch_id="other-batch", evidence_id_hex=EV3)
        current_ledger = self.ledger_path.read_bytes()
        self.ledger_path.write_bytes(alternate.path.read_bytes())
        mismatch = self._new_gate(anchor=True, load_on_init=False)
        self.assertFalse(mismatch.self_check())
        fault = AuditLogger(self.audit_path).read_events()[-1]
        self.assertEqual((fault["event"], fault["reason"]), ("fault", "audit_anchor_failure"))
        self.assertIn("ledger_anchor_mismatch", fault["detail"])
        self.ledger_path.write_bytes(current_ledger)
        self.assertTrue(mismatch.recover(RECOVERY_TOKEN))

    def test_anchor_at_counter_zero_passes_and_ledger_advance_remains_valid(self):
        FreshnessLedger(self.ledger_path)  # provision empty ledger (counter 0)
        self._write_anchor()  # empty audit chain + counter 0
        gate = self._new_gate(anchor=True)
        self.assertTrue(gate.self_check())
        self.assertTrue(gate.authorize(*self._bundle(1), expected_job_id="job-A").accepted)
        restarted = self._new_gate(anchor=True)
        self.assertTrue(restarted.self_check())
        self.assertEqual(restarted.last_counter, 1)
        self.assertTrue(restarted.authorize(*self._bundle(2), expected_job_id="job-A").accepted)

    def test_unbound_checkpoint_ignores_ledger_rollback(self):
        gate = self._new_gate()
        self.assertTrue(gate.self_check())
        initial_ledger = self.ledger_path.read_bytes()
        self.assertTrue(gate.authorize(*self._bundle(1), expected_job_id="job-A").accepted)
        self._write_anchor(ledger_bound=False)
        self.ledger_path.write_bytes(initial_ledger)  # counter 1 -> 0, not bound by the checkpoint
        boot = self._new_gate(anchor=True, load_on_init=False)
        self.assertTrue(boot.self_check())
        self.assertEqual(boot.state, GateState.WAIT_REQUEST)
        self.assertEqual(boot.last_counter, 0)


class KeyCustodyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.signer = Signer.generate()

    def test_env_signer_roundtrip_and_encrypted_pem(self):
        pem = self.signer.to_pem().decode("utf-8")
        with patch.dict(os.environ, {"PEA_SIGNING_KEY_PEM": pem}, clear=False):
            loaded = load_signer_from_env()
        self.assertEqual(loaded.key_id, self.signer.key_id)
        self.assertTrue(loaded.verifier().verify(b"message", loaded.sign(b"message")))

        encrypted = self.signer.to_pem(password=b"unit-test-password").decode("utf-8")
        env = {"TEST_CP_KEY": encrypted, "TEST_CP_PASSWORD": "unit-test-password"}
        with patch.dict(os.environ, env, clear=False):
            loaded = load_signer_from_env(key_env="TEST_CP_KEY", password_env="TEST_CP_PASSWORD")
        self.assertEqual(loaded.key_id, self.signer.key_id)
        with patch.dict(
            os.environ, {"TEST_CP_KEY": encrypted, "TEST_CP_PASSWORD": "wrong-password"}, clear=False
        ):
            with self.assertRaises(KeyCustodyError) as caught:
                load_signer_from_env(key_env="TEST_CP_KEY", password_env="TEST_CP_PASSWORD")
        self.assertIn("key_invalid_or_wrong_password", str(caught.exception))
        self.assertNotIn("wrong-password", str(caught.exception))
        with patch.dict(os.environ, {"TEST_CP_KEY": encrypted}, clear=False):
            os.environ.pop("TEST_CP_PASSWORD", None)
            with self.assertRaises(KeyCustodyError) as caught:
                load_signer_from_env(key_env="TEST_CP_KEY", password_env="TEST_CP_PASSWORD")
        self.assertNotIn("unit-test-password", str(caught.exception))

    def test_env_loader_errors(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PEA_TEST_MISSING_KEY", None)
            with self.assertRaises(KeyCustodyError) as caught:
                load_signer_from_env(key_env="PEA_TEST_MISSING_KEY")
            self.assertIn("key_env_missing", str(caught.exception))
        with patch.dict(os.environ, {"PEA_TEST_EMPTY_KEY": "   "}, clear=False):
            with self.assertRaises(KeyCustodyError) as caught:
                load_signer_from_env(key_env="PEA_TEST_EMPTY_KEY")
            self.assertIn("key_env_missing", str(caught.exception))
        with patch.dict(os.environ, {"PEA_TEST_BAD_KEY": "not a pem"}, clear=False):
            with self.assertRaises(KeyCustodyError) as caught:
                load_signer_from_env(key_env="PEA_TEST_BAD_KEY")
            self.assertIn("key_invalid_or_wrong_password", str(caught.exception))
        public_pem = self.signer.verifier().to_pem().decode("utf-8")
        with patch.dict(os.environ, {"PEA_TEST_PRIVATE_AS_PUBLIC": public_pem}, clear=False):
            with self.assertRaises(KeyCustodyError):
                load_signer_from_env(key_env="PEA_TEST_PRIVATE_AS_PUBLIC")
        with self.assertRaises(ValueError):
            load_signer_from_env(key_env="")
        with self.assertRaises(ValueError):
            load_signer_from_env(password_env="")

    def test_file_loaders_roundtrip_and_errors(self):
        private_path = self.tmp / "checkpoint.key"
        public_path = self.tmp / "checkpoint.pub"
        private_path.write_bytes(self.signer.to_pem())
        public_path.write_bytes(self.signer.verifier().to_pem())
        if os.name == "posix":
            os.chmod(private_path, 0o600)
        loaded = load_signer_from_file(private_path)
        self.assertEqual(loaded.key_id, self.signer.key_id)
        verifier = load_verifier_from_file(public_path)
        self.assertEqual(verifier.key_id, self.signer.key_id)

        encrypted_path = self.tmp / "checkpoint-encrypted.key"
        encrypted_path.write_bytes(self.signer.to_pem(password=b"file-password"))
        if os.name == "posix":
            os.chmod(encrypted_path, 0o600)
        self.assertEqual(load_signer_from_file(encrypted_path, password="file-password").key_id, self.signer.key_id)
        self.assertEqual(
            load_signer_from_file(encrypted_path, password=b"file-password").key_id, self.signer.key_id
        )
        with self.assertRaises(KeyCustodyError) as caught:
            load_signer_from_file(encrypted_path, password="wrong")
        self.assertNotIn("file-password", str(caught.exception))

        with self.assertRaises(KeyCustodyError) as caught:
            load_signer_from_file(self.tmp / "missing.key")
        self.assertIn("key_file_unreadable", str(caught.exception))
        bad_path = self.tmp / "bad.key"
        bad_path.write_text("not a pem", encoding="utf-8")
        if os.name == "posix":
            os.chmod(bad_path, 0o600)  # exercise the PEM-parse error path, not the permission check
        with self.assertRaises(KeyCustodyError) as caught:
            load_signer_from_file(bad_path)
        self.assertIn("key_invalid_or_wrong_password", str(caught.exception))
        with self.assertRaises(KeyCustodyError):
            load_verifier_from_file(self.tmp / "missing.pub")
        bad_public = self.tmp / "bad.pub"
        bad_public.write_text("not a pem", encoding="utf-8")
        with self.assertRaises(KeyCustodyError) as caught:
            load_verifier_from_file(bad_public)
        self.assertIn("public_key_invalid", str(caught.exception))
        with self.assertRaises(KeyCustodyError):
            load_verifier_from_file(private_path)  # not a public-key PEM
        with self.assertRaises(TypeError):
            load_signer_from_file(123)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            load_verifier_from_file(123)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            load_signer_from_file(private_path, password=123)  # type: ignore[arg-type]

    @unittest.skipUnless(os.name == "posix", "POSIX file-mode check not available on this platform")
    def test_posix_open_key_file_permissions_are_refused(self):
        private_path = self.tmp / "open.key"
        private_path.write_bytes(self.signer.to_pem())
        os.chmod(private_path, 0o644)
        with self.assertRaises(KeyCustodyError) as caught:
            load_signer_from_file(private_path)
        self.assertIn("key_file_permissions_too_open", str(caught.exception))
        self.assertEqual(load_signer_from_file(private_path, enforce_permissions=False).key_id, self.signer.key_id)
        os.chmod(private_path, 0o600)
        self.assertEqual(load_signer_from_file(private_path).key_id, self.signer.key_id)

    def test_verifier_loader_from_env(self):
        pem = self.signer.verifier().to_pem().decode("utf-8")
        with patch.dict(os.environ, {"PEA_CHECKPOINT_PUBLIC_KEY_PEM": pem}, clear=False):
            self.assertEqual(load_verifier_from_env().key_id, self.signer.key_id)
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PEA_TEST_MISSING_PUBLIC", None)
            with self.assertRaises(KeyCustodyError) as caught:
                load_verifier_from_env(key_env="PEA_TEST_MISSING_PUBLIC")
            self.assertIn("key_env_missing", str(caught.exception))
        with patch.dict(os.environ, {"PEA_TEST_BAD_PUBLIC": "bad pem"}, clear=False):
            with self.assertRaises(KeyCustodyError) as caught:
                load_verifier_from_env(key_env="PEA_TEST_BAD_PUBLIC")
            self.assertIn("public_key_invalid", str(caught.exception))
        with self.assertRaises(ValueError):
            load_verifier_from_env(key_env="")


class CheckpointCliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.ledger_path = self.tmp / "ledger.json"
        self.audit_path = self.tmp / "audit.jsonl"
        self.checkpoint_path = self.tmp / "checkpoint.json"
        self.checkpoint_signer = Signer.generate()
        ledger = FreshnessLedger(self.ledger_path)
        ledger.commit(1, batch_id="batch-1", evidence_id_hex=EV1)
        audit = AuditLogger(self.audit_path)
        audit.log("first")
        audit.log("released", counter=1)

    def _env(self, password: str | None = None) -> dict:
        env = {
            "TEST_CP_KEY": self.checkpoint_signer.to_pem(password=password.encode() if password else None).decode("utf-8"),
            "TEST_CP_PUBLIC": self.checkpoint_signer.verifier().to_pem().decode("utf-8"),
        }
        if password:
            env["TEST_CP_PASSWORD"] = password
        return env

    def _run(self, argv: list[str], env: dict | None = None) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, env or self._env(), clear=False), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = run_audit_checkpoint.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_create_and_verify_roundtrip_with_env_keys(self):
        code, out, err = self._run(
            [
                "create", "--audit", str(self.audit_path), "--ledger", str(self.ledger_path),
                "--out", str(self.checkpoint_path), "--signing-key-env", "TEST_CP_KEY",
            ]
        )
        self.assertEqual(code, 0, err)
        summary = json.loads(out)
        self.assertEqual(summary["audit_record_count"], 2)
        self.assertEqual(summary["ledger_last_counter"], 1)
        self.assertEqual(summary["key_id"], self.checkpoint_signer.key_id)
        self.assertNotIn("PEM", out)
        self.assertTrue(self.checkpoint_path.exists())

        verify_argv = [
            "verify", "--audit", str(self.audit_path), "--ledger", str(self.ledger_path),
            "--checkpoint", str(self.checkpoint_path), "--public-key-env", "TEST_CP_PUBLIC",
        ]
        code, out, err = self._run(verify_argv)
        self.assertEqual(code, 0, err)
        self.assertTrue(json.loads(out)["verified"])

        # Extending the chain keeps the anchor valid; truncating below it is rejected.
        AuditLogger(self.audit_path).log("after-checkpoint")
        self.assertEqual(self._run(verify_argv)[0], 0)
        original = self.audit_path.read_bytes()
        self.audit_path.write_text("", encoding="utf-8")
        code, out, err = self._run(verify_argv)
        self.assertEqual(code, 2)
        self.assertIn("audit_rollback_detected", err)
        self.audit_path.write_bytes(original)

        # A checkpoint bound to the ledger needs the ledger to verify.
        code, _, err = self._run(["verify", "--audit", str(self.audit_path), "--checkpoint", str(self.checkpoint_path), "--public-key-env", "TEST_CP_PUBLIC"])
        self.assertEqual(code, 2)
        self.assertIn("ledger_required_for_checkpoint", err)

    def test_create_and_verify_with_files_and_encrypted_key(self):
        private_file = self.tmp / "checkpoint.key"
        public_file = self.tmp / "checkpoint.pub"
        private_file.write_text(self._env(password="pw-for-test")["TEST_CP_KEY"], encoding="utf-8")
        public_file.write_text(self.checkpoint_signer.verifier().to_pem().decode("utf-8"), encoding="utf-8")
        if os.name == "posix":
            os.chmod(private_file, 0o600)
        env = {"TEST_CP_PASSWORD": "pw-for-test"}
        code, out, err = self._run(
            [
                "create", "--audit", str(self.audit_path), "--ledger", str(self.ledger_path),
                "--out", str(self.checkpoint_path), "--signing-key-file", str(private_file),
                "--password-env", "TEST_CP_PASSWORD",
            ],
            env=env,
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["audit_record_count"], 2)
        code, out, err = self._run(
            [
                "verify", "--audit", str(self.audit_path), "--ledger", str(self.ledger_path),
                "--checkpoint", str(self.checkpoint_path), "--public-key-file", str(public_file),
            ],
            env={},
        )
        self.assertEqual(code, 0, err)
        self.assertTrue(json.loads(out)["verified"])
        # Wrong password is a clean error and never echoes the secret.
        code, _, err = self._run(
            [
                "create", "--audit", str(self.audit_path), "--ledger", str(self.ledger_path),
                "--out", str(self.checkpoint_path), "--signing-key-file", str(private_file),
                "--password-env", "TEST_CP_PASSWORD",
            ],
            env={"TEST_CP_PASSWORD": "wrong-password"},
        )
        self.assertEqual(code, 2)
        self.assertIn("key_invalid_or_wrong_password", err)
        self.assertNotIn("wrong-password", err)
        self.assertNotIn("pw-for-test", err)

    def test_cli_errors_are_reported_without_tracebacks(self):
        base = ["create", "--audit", str(self.audit_path), "--ledger", str(self.ledger_path), "--out", str(self.checkpoint_path)]
        code, _, err = self._run(base + ["--signing-key-env", "MISSING_CP_KEY"], env={})
        self.assertEqual(code, 2)
        self.assertIn("key_env_missing", err)

        code, _, err = self._run(
            ["create", "--audit", str(self.audit_path), "--ledger", str(self.tmp / "missing-ledger.json"), "--out", str(self.checkpoint_path), "--signing-key-env", "TEST_CP_KEY"]
        )
        self.assertEqual(code, 2)
        self.assertIn("ledger_missing", err)

        self.audit_path.write_text('{"event":"broken"}\n', encoding="utf-8")
        code, _, err = self._run(base + ["--signing-key-env", "TEST_CP_KEY"])
        self.assertEqual(code, 2)
        self.assertIn("audit_", err)
        self.assertNotIn("Traceback", err)

        self.audit_path.write_text(AuditLogger(self.tmp / "unused.jsonl").read_events().__str__(), encoding="utf-8")
        code, _, err = self._run(
            ["verify", "--audit", str(self.audit_path), "--checkpoint", str(self.tmp / "missing-checkpoint.json"), "--public-key-env", "TEST_CP_PUBLIC"]
        )
        self.assertEqual(code, 2)
        self.assertIn("checkpoint_", err)

    def test_cli_runs_as_subprocess(self):
        env = {**os.environ, **self._env()}
        result = subprocess.run(
            [
                sys.executable, str(ROOT / "run_audit_checkpoint.py"), "create",
                "--audit", str(self.audit_path), "--ledger", str(self.ledger_path),
                "--out", str(self.checkpoint_path), "--signing-key-env", "TEST_CP_KEY",
            ],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["audit_record_count"], 2)


if __name__ == "__main__":
    unittest.main()
