"""End-to-end software demo for evidence protocol v0.2 (Ed25519 + persistent ledger).

Run from the repository root (after ``pip install -e .``):
    python run_protocol_demo.py
"""
from __future__ import annotations

import hashlib
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from pea.audit import AuditLogger
from pea.consumer import MockVerifiedConsumer, QiskitWorkflowConsumer
from pea.gate import ReleaseGate
from pea.health import assess_batch
from pea.keys import Signer, Verifier
from pea.ledger import FreshnessLedger
from pea.protocol import EvidenceContext, build_evidence_record, sign_record
from pea.source import SyntheticSource

POLICY = "demo-v1"
RECOVERY_TOKEN = b"demo-recovery-token-not-for-production"
FIRMWARE_DIGEST = hashlib.sha256(b"synthetic-demo-firmware-v0.2").digest()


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


def _gate(verifier: Verifier, ledger: FreshnessLedger, audit_path: Path) -> ReleaseGate:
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


def main() -> None:
    print("=== Photonic Entropy Assurance: evidence protocol v0.2 (software demo) ===")
    print("NOTICE: synthetic test bytes only; no photonic source, no entropy certification.")
    with tempfile.TemporaryDirectory(prefix="pea-protocol-demo-") as tmp:
        ledger_path = Path(tmp) / "ledger.json"
        audit_path = Path(tmp) / "audit.jsonl"
        signer = Signer.generate()
        verifier = signer.verifier()
        context = _context()
        print(f"[setup] Ed25519 key_id={signer.key_id} (ephemeral demo key; ledger/audit in temp dir)")

        gate = _gate(verifier, FreshnessLedger(ledger_path), audit_path)
        print(f"[setup] self_check={gate.self_check()} state={gate.state.value}")
        try:
            from qiskit import QuantumCircuit  # noqa: F401

            consumer = QiskitWorkflowConsumer(verifier, POLICY)
        except ImportError:
            consumer = MockVerifiedConsumer(verifier, POLICY)
        print(f"[setup] consumer={consumer.consumer_name}")

        source = SyntheticSource(seed=20261231)

        # [1] Valid batch -> release -> independent consumer verification.
        b1 = source.acquire("qjob-001", 2048)
        h1 = assess_batch(b1.payload)
        e1 = build_evidence_record(b1, h1, counter=1, context=context, key_id=signer.key_id)
        s1 = sign_record(e1, signer)
        d1 = gate.authorize(b1, h1, e1, s1, "qjob-001")
        _show("\n[1] Valid batch", d1)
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
        h_tamper = assess_batch(b_tamper.payload)
        e_tamper = build_evidence_record(b_tamper, h_tamper, counter=2, context=context, key_id=signer.key_id)
        s_tamper = sign_record(e_tamper, signer)
        tampered = replace(b_tamper, payload=b_tamper.payload[:-1] + bytes([b_tamper.payload[-1] ^ 1]))
        _show("\n[2] Modified payload", gate.authorize(tampered, h_tamper, e_tamper, s_tamper, "qjob-001"))

        # [3] Replay on the same gate -> persistent ledger already consumed counter 1.
        _show("\n[3] Replay (same gate)", gate.authorize(b1, h1, e1, s1, "qjob-001"))

        # [4] Replay after gate restart using the same ledger file.
        gate2 = _gate(verifier, FreshnessLedger(ledger_path), audit_path)
        print(f"\n[4] Gate restart: self_check={gate2.self_check()} last_counter={gate2.last_counter}")
        _show("[4] Replay (after restart)", gate2.authorize(b1, h1, e1, s1, "qjob-001"))

        # [5] Fresh batch submitted to the wrong job.
        b2 = source.acquire("qjob-002", 2048)
        h2 = assess_batch(b2.payload)
        e2 = build_evidence_record(b2, h2, counter=2, context=context, key_id=signer.key_id)
        s2 = sign_record(e2, signer)
        _show("\n[5] Wrong job", gate2.authorize(b2, h2, e2, s2, "qjob-999"))

        # [6] Signed evidence modified after signing.
        e2_tampered = replace(e2, controller_id="attacker-controller")
        _show("\n[6] Tampered evidence", gate2.authorize(b2, h2, e2_tampered, s2, "qjob-002"))

        # [7] Corrupt ledger at boot -> sticky FAULT; authorised recovery after repair.
        saved = ledger_path.read_bytes()
        ledger_path.write_text("{corrupt", encoding="utf-8")
        gate3 = _gate(verifier, FreshnessLedger(ledger_path, load_on_init=False), audit_path)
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

        events = AuditLogger(audit_path).read_events()
        print(f"\n[audit] {len(events)} audit events recorded during demo (temporary JSONL deleted on exit)")


if __name__ == "__main__":
    main()
