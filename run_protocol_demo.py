"""End-to-end software demo for evidence protocol v0.3 / health policy v0.3.

Run from the repository root (after ``pip install -e ".[dev]"``):
    python run_protocol_demo.py

Synthetic test bytes only; no photonic source, no entropy certification.
"""
from __future__ import annotations

import hashlib
import random
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from pea.audit import AuditLogger
from pea.checkpoint import sign_checkpoint, verify_anchor_file, write_checkpoint
from pea.consumer import MockVerifiedConsumer, QiskitWorkflowConsumer
from pea.faults import generate_case, normal_telemetry
from pea.gate import ReleaseGate
from pea.health_policy import assess_health
from pea.keyring import KeyRegistry
from pea.keys import Signer, Verifier
from pea.ledger import FreshnessLedger
from pea.protocol import EvidenceContext, build_evidence_record, sign_record
from pea.source import SyntheticBatch, SyntheticSource

POLICY = "demo-v1"
RECOVERY_TOKEN = b"demo-recovery-token-not-for-production"
FIRMWARE_DIGEST = hashlib.sha256(b"synthetic-demo-firmware-v0.3").digest()


def _context() -> EvidenceContext:
    return EvidenceContext(
        source_id="SYNTHETIC_TEST_SOURCE",
        acquisition_id="synthetic-acquisition-001",
        configuration_id="synthetic-config-001",
        calibration_id="synthetic-calibration-001",
        controller_id="synthetic-controller-001",
        firmware_digest=FIRMWARE_DIGEST,
        policy_version=POLICY,
    )


def _gate(verifier: Verifier | KeyRegistry, ledger: FreshnessLedger, audit_path: Path) -> ReleaseGate:
    return ReleaseGate(
        verifier,
        ledger,
        approved_policy_version=POLICY,
        approved_configuration_ids={"synthetic-config-001"},
        approved_calibration_ids={"synthetic-calibration-001"},
        gate_id="pea-gate-demo-001",
        recovery_token=RECOVERY_TOKEN,
        audit_logger=AuditLogger(audit_path),
    )


def _show(label: str, decision) -> None:
    print(f"{label}: accepted={decision.accepted} reasons={list(decision.reasons)} state={decision.state.value}")


def _normal_telemetry(batch, tag: str):
    return normal_telemetry(batch, rng=random.Random(f"pea-demo:{tag}"), session_id=f"syn-session-demo-{tag}")


def _assess(batch, telemetry, context: EvidenceContext):
    return assess_health(
        batch.payload,
        telemetry,
        expected_batch_id=batch.batch_id,
        expected_configuration_id=context.configuration_id,
        expected_calibration_id=context.calibration_id,
    )


def main() -> None:
    print("=== Photonic Entropy Assurance: evidence protocol v0.3 + key lifecycle/audit (software demo) ===")
    print("NOTICE: synthetic test bytes and synthetic telemetry only; no photonic source, no entropy certification.")
    print("NOTICE: software-only key lifecycle, unkeyed audit hash chain and local signed checkpoint; "
          "not a hardware root of trust.")
    with tempfile.TemporaryDirectory(prefix="pea-protocol-demo-") as tmp:
        ledger_path = Path(tmp) / "ledger.json"
        audit_path = Path(tmp) / "audit.jsonl"
        keys_path = Path(tmp) / "keyring.json"
        signer = Signer.generate()
        registry = KeyRegistry(keys_path)
        registry.register_active(signer.verifier())
        context = _context()
        print(f"[setup] Ed25519 key_id={signer.key_id} (ephemeral demo key; ledger/keyring/audit in temp dir)")

        gate = _gate(registry, FreshnessLedger(ledger_path), audit_path)
        print(f"[setup] self_check={gate.self_check()} state={gate.state.value}")
        try:
            from qiskit import QuantumCircuit  # noqa: F401

            consumer = QiskitWorkflowConsumer(registry, POLICY)
        except ImportError:
            consumer = MockVerifiedConsumer(registry, POLICY)
        print(f"[setup] consumer={consumer.consumer_name} (shares the gate's key registry)")

        source = SyntheticSource(seed=20261231)

        # [1] Valid batch + in-range synthetic telemetry -> health pass -> release -> consumer re-verifies.
        b1 = source.acquire("qjob-001", 2048)
        t1 = _normal_telemetry(b1, "batch-1")
        h1 = _assess(b1, t1, context)
        e1 = build_evidence_record(b1, h1, counter=1, context=context, key_id=signer.key_id)
        s1 = sign_record(e1, signer)
        d1 = gate.authorize(b1, h1, e1, s1, "qjob-001")
        _show("\n[1] Valid batch", d1)
        print(f"[1] Health: passed={h1.passed} rct_max_run={h1.rct_max_run}/{h1.rct_cutoff} apt_max_count={h1.apt_max_count}/{h1.apt_cutoff}")
        if d1.accepted:
            result = consumer.submit(d1.release, expected_job_id="qjob-001")
            if result.get("status") == "SIMULATED":
                print(
                    f"[1] Consumer: {result['consumer']} status={result['status']} job_id={result['job_id']} "
                    f"shots={result['shots']} distinct_outcomes={len(result['counts'])}"
                )
            else:
                print(f"[1] Consumer: {result}")

        # [2] Payload modified after signing (fresh, unconsumed batch) -> digest mismatch only.
        # Using a fresh batch isolates tamper detection from replay detection.
        b_tamper = source.acquire("qjob-001", 2048)
        t_tamper = _normal_telemetry(b_tamper, "tamper")
        h_tamper = _assess(b_tamper, t_tamper, context)
        e_tamper = build_evidence_record(b_tamper, h_tamper, counter=2, context=context, key_id=signer.key_id)
        s_tamper = sign_record(e_tamper, signer)
        tampered = replace(b_tamper, payload=b_tamper.payload[:-1] + bytes([b_tamper.payload[-1] ^ 1]))
        _show("\n[2] Modified payload", gate.authorize(tampered, h_tamper, e_tamper, s_tamper, "qjob-001"))

        # [3] Replay on the same gate -> persistent ledger already consumed counter 1.
        _show("\n[3] Replay (same gate)", gate.authorize(b1, h1, e1, s1, "qjob-001"))

        # [4] Replay after gate restart using the same ledger and key registry files.
        gate2 = _gate(KeyRegistry(keys_path), FreshnessLedger(ledger_path), audit_path)
        print(f"\n[4] Gate restart: self_check={gate2.self_check()} last_counter={gate2.last_counter}")
        _show("[4] Replay (after restart)", gate2.authorize(b1, h1, e1, s1, "qjob-001"))

        # [5] Fresh batch submitted to the wrong job.
        b2 = source.acquire("qjob-002", 2048)
        t2 = _normal_telemetry(b2, "batch-2")
        h2 = _assess(b2, t2, context)
        e2 = build_evidence_record(b2, h2, counter=2, context=context, key_id=signer.key_id)
        s2 = sign_record(e2, signer)
        _show("\n[5] Wrong job", gate2.authorize(b2, h2, e2, s2, "qjob-999"))

        # [6] Signed evidence modified after signing.
        e2_tampered = replace(e2, controller_id="attacker-controller")
        _show("\n[6] Tampered evidence", gate2.authorize(b2, h2, e2_tampered, s2, "qjob-002"))

        # [7] Corrupt ledger at boot -> sticky FAULT; authorised recovery after repair.
        saved = ledger_path.read_bytes()
        ledger_path.write_text("{corrupt", encoding="utf-8")
        # gate3 shares the setup registry object with the consumer, so key lifecycle
        # changes made below are visible to both at runtime.
        gate3 = _gate(registry, FreshnessLedger(ledger_path, load_on_init=False), audit_path)
        print(f"\n[7] Corrupt ledger at boot: self_check={gate3.self_check()} state={gate3.state.value}")
        _show("[7] Request while faulted", gate3.authorize(b2, h2, e2, s2, "qjob-002"))
        ledger_path.write_bytes(saved)
        print(f"[7] recover(wrong token)={gate3.recover(b'wrong-token')} state={gate3.state.value}")
        print(f"[7] recover(valid token)={gate3.recover(RECOVERY_TOKEN)} state={gate3.state.value}")
        d7 = gate3.authorize(b2, h2, e2, s2, "qjob-002")
        _show("[7] Fresh batch after recovery", d7)
        if d7.accepted:
            result = consumer.submit(d7.release, expected_job_id="qjob-002")
            print(f"[7] Consumer status={result.get('status')} job_id={result.get('job_id')}")

        # [8] Health-policy fault (E4 stuck run, SYNTHETIC): signed evidence cannot rescue a failed health report.
        # The fault generator numbers its own batches from 1, so re-label the batch to keep it distinct
        # from the demo batches that the freshness ledger has already seen.
        case = generate_case(20261231, 0, "E4", "stuck_run")
        fault_batch = SyntheticBatch(
            batch_id="syn-batch-fault-000001", job_id=case.batch.job_id, payload=case.batch.payload
        )
        fault_tel = replace(case.telemetry, batch_id=fault_batch.batch_id)
        h_fault = assess_health(fault_batch.payload, fault_tel, expected_batch_id=fault_batch.batch_id)
        print(
            f"\n[8] Health fault {case.fault_id}/{case.variant} label={case.execution_label}: "
            f"passed={h_fault.passed} reasons={list(h_fault.reasons)}"
        )
        e_fault = build_evidence_record(fault_batch, h_fault, counter=3, context=context, key_id=signer.key_id)
        s_fault = sign_record(e_fault, signer)
        _show("[8] Faulted batch at gate", gate3.authorize(fault_batch, h_fault, e_fault, s_fault, fault_batch.job_id))
        print(f"[8] last_counter unchanged after denial: {gate3.last_counter}")

        # [9] Telemetry-envelope fault (E2 simulated optical attenuation): synthetic payload looks fine,
        # but the simulated telemetry reading is outside the demonstration envelope.
        case_e2 = generate_case(20261231, 0, "E2", "attenuation")
        fault2_batch = SyntheticBatch(
            batch_id="syn-batch-fault-000002", job_id=case_e2.batch.job_id, payload=case_e2.batch.payload
        )
        fault2_tel = replace(case_e2.telemetry, batch_id=fault2_batch.batch_id)
        h_fault2 = assess_health(fault2_batch.payload, fault2_tel, expected_batch_id=fault2_batch.batch_id)
        print(
            f"\n[9] Telemetry fault {case_e2.fault_id}/{case_e2.variant} label={case_e2.execution_label}: "
            f"passed={h_fault2.passed} reasons={list(h_fault2.reasons)}"
        )
        e_fault2 = build_evidence_record(fault2_batch, h_fault2, counter=4, context=context, key_id=signer.key_id)
        s_fault2 = sign_record(e_fault2, signer)
        _show("[9] Faulted batch at gate", gate3.authorize(fault2_batch, h_fault2, e_fault2, s_fault2, fault2_batch.job_id))
        print(f"[9] last_counter unchanged after denial: {gate3.last_counter}")

        # [10] Key lifecycle: rotate to a new active key, accept a retired-key bundle,
        # revoke the retired key, remove the active key at runtime, then rotate again.
        signer_b = Signer.generate()
        signer_c = Signer.generate()
        print("\n[10] Key lifecycle (software registry shared by gate and consumer)")
        print(f"[10] rotate_to={signer_b.key_id}: ok={gate3.rotate_key(signer_b.verifier())} "
              f"active={gate3.key_registry.active_key_id} trusted={list(gate3.key_registry.trusted_key_ids)}")

        b_ret = source.acquire("qjob-003", 2048)
        h_ret = _assess(b_ret, _normal_telemetry(b_ret, "batch-retired"), context)
        e_ret = build_evidence_record(b_ret, h_ret, counter=3, context=context, key_id=signer.key_id)
        s_ret = sign_record(e_ret, signer)
        d_ret = gate3.authorize(b_ret, h_ret, e_ret, s_ret, "qjob-003")
        _show("[10] Retired-key bundle after rotation", d_ret)
        if d_ret.accepted:
            result = consumer.submit(d_ret.release, expected_job_id="qjob-003")
            print(f"[10] Consumer before revocation: status={result.get('status')} reasons={result.get('reasons')}")

        print(f"[10] revoke retired key {signer.key_id}: ok={gate3.revoke_key(signer.key_id)}")
        if d_ret.accepted:
            result = consumer.submit(d_ret.release, expected_job_id="qjob-003")
            print(f"[10] Consumer after revocation (same release object): status={result.get('status')} "
                  f"reasons={result.get('reasons')}")
        b_old = source.acquire("qjob-004", 2048)
        h_old = _assess(b_old, _normal_telemetry(b_old, "batch-old-denied"), context)
        e_old = build_evidence_record(b_old, h_old, counter=4, context=context, key_id=signer.key_id)
        s_old = sign_record(e_old, signer)
        _show("[10] Revoked-key bundle at gate", gate3.authorize(b_old, h_old, e_old, s_old, "qjob-004"))
        print(f"[10] last_counter after revoked-key denial (unchanged): {gate3.last_counter}")

        e_new = build_evidence_record(b_old, h_old, counter=4, context=context, key_id=signer_b.key_id)
        s_new = sign_record(e_new, signer_b)
        d_new = gate3.authorize(b_old, h_old, e_new, s_new, "qjob-004")
        _show("[10] New-active-key bundle", d_new)
        if d_new.accepted:
            result = consumer.submit(d_new.release, expected_job_id="qjob-004")
            print(f"[10] Consumer for new active key: status={result.get('status')} reasons={result.get('reasons')}")

        print(f"[10] remove active key {signer_b.key_id} at runtime: ok={gate3.remove_key(signer_b.key_id)}")
        b_rem = source.acquire("qjob-005", 2048)
        h_rem = _assess(b_rem, _normal_telemetry(b_rem, "batch-removed"), context)
        e_rem = build_evidence_record(b_rem, h_rem, counter=5, context=context, key_id=signer_b.key_id)
        s_rem = sign_record(e_rem, signer_b)
        _show("[10] Removed-key bundle at gate", gate3.authorize(b_rem, h_rem, e_rem, s_rem, "qjob-005"))
        print(f"[10] last_counter after removed-key denial (unchanged): {gate3.last_counter}")

        print(f"[10] rotate_to={signer_c.key_id}: ok={gate3.rotate_key(signer_c.verifier())} "
              f"active={gate3.key_registry.active_key_id} trusted={list(gate3.key_registry.trusted_key_ids)}")
        e_c = build_evidence_record(b_rem, h_rem, counter=5, context=context, key_id=signer_c.key_id)
        s_c = sign_record(e_c, signer_c)
        d_c = gate3.authorize(b_rem, h_rem, e_c, s_c, "qjob-005")
        _show("[10] Replacement-key bundle", d_c)
        if d_c.accepted:
            result = consumer.submit(d_c.release, expected_job_id="qjob-005")
            print(f"[10] Consumer for replacement key: status={result.get('status')} reasons={result.get('reasons')}")

        logger = AuditLogger(audit_path)
        count, head = logger.verify()
        events = logger.read_events()
        names = [event["event"] for event in events]
        key_events = [name for name in names if name.startswith("key_")]
        print(f"\n[audit] {count} chained audit events verified; head={head[:16]}... "
              f"key_events={key_events}")
        print("[audit] chain is unkeyed SHA-256 (software tamper-evidence only); "
              "temporary JSONL deleted on exit")

        # [11] Signed audit/ledger checkpoint (software anchor): sign the current chain head
        # and ledger state; a fresh gate verifies the anchor at startup, and a tail rollback
        # below the anchored position faults the gate until the original files are restored.
        print("\n[11] Signed audit/ledger checkpoint (software anchor; local files only)")
        anchor_signer = Signer.generate()
        anchor_path = Path(tmp) / "audit.checkpoint.json"
        latest = logger.read_events()
        ledger_state = FreshnessLedger(ledger_path)
        checkpoint = sign_checkpoint(
            anchor_signer,
            audit_record_count=len(latest),
            audit_head_hash=latest[-1]["entry_hash"],
            ledger_last_counter=ledger_state.last_counter,
            ledger_integrity_sha256=ledger_state.integrity_checksum,
        )
        write_checkpoint(anchor_path, checkpoint)
        payload = verify_anchor_file(anchor_path, anchor_signer.verifier(), audit=logger, ledger=ledger_state)
        print(f"[11] anchor written+verified: records={payload['audit_record_count']} "
              f"ledger_last_counter={payload['ledger_last_counter']} key_id={anchor_signer.key_id}")

        def _anchored_gate() -> ReleaseGate:
            return ReleaseGate(
                KeyRegistry(keys_path),
                FreshnessLedger(ledger_path),
                approved_policy_version=POLICY,
                approved_configuration_ids={"synthetic-config-001"},
                approved_calibration_ids={"synthetic-calibration-001"},
                gate_id="pea-gate-demo-001",
                recovery_token=RECOVERY_TOKEN,
                audit_logger=AuditLogger(audit_path),
                audit_anchor_path=anchor_path,
                audit_anchor_verifier=anchor_signer.verifier(),
            )

        full_audit = audit_path.read_bytes()
        anchored = _anchored_gate()
        print(f"[11] fresh anchored gate self_check={anchored.self_check()} "
              f"state={anchored.state.value} last_counter={anchored.last_counter}")

        lines = full_audit.decode("utf-8").splitlines()
        audit_path.write_text("\n".join(lines[: len(lines) - 3]) + "\n", encoding="utf-8")
        rolled_back = _anchored_gate()
        self_check_ok = rolled_back.self_check()
        fault = AuditLogger(audit_path).read_events()[-1]
        print(f"[11] audit tail rolled back by 3 records: self_check={self_check_ok} "
              f"state={rolled_back.state.value} fault_reason={fault.get('reason')} "
              f"detail={fault.get('detail')}")
        audit_path.write_bytes(full_audit)
        print(f"[11] original audit file restored: recover={rolled_back.recover(RECOVERY_TOKEN)} "
              f"state={rolled_back.state.value}")
        print("[11] anchor is a local software-signed file; an attacker who can rewrite both the anchor "
              "and the data files is not detected")


if __name__ == "__main__":
    main()
