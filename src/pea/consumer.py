"""Downstream consumers for the assurance prototype.

``MockQuantumWorkflowConsumer`` is the legacy MVP stub. The verified consumers
accept only an :class:`pea.gate.ApprovedRelease` minted by the release gate,
independently re-verify the evidence signature and payload binding, and refuse
everything else. ``QiskitWorkflowConsumer`` demonstrates workflow use of a
released batch as simulator randomness — it is not evidence of quantum entropy.
"""
from __future__ import annotations

import hashlib
import hmac

from .keyring import KeyRegistry
from .keys import Verifier
from .protocol import HEALTH_POLICY_ID, EvidenceRecord, signing_message


class MockQuantumWorkflowConsumer:
    """Legacy MVP mock consumer. Not a quantum processor and performs no verification."""

    def submit(self, payload: bytes, job_id: str):
        return {
            "consumer": "MOCK_QUANTUM_WORKFLOW",
            "job_id": job_id,
            "received_bytes": len(payload),
            "status": "SUBMITTED",
        }


class VerifiedWorkflowConsumer:
    """Base consumer that independently verifies an ApprovedRelease before use."""

    consumer_name = "VERIFIED_WORKFLOW"

    def __init__(
        self,
        verifier: Verifier | KeyRegistry,
        approved_policy_version: str,
        approved_health_policy_id: str = HEALTH_POLICY_ID,
    ):
        if isinstance(verifier, Verifier):
            self._keys = KeyRegistry.from_verifier(verifier)
        elif isinstance(verifier, KeyRegistry):
            self._keys = verifier
        else:
            raise TypeError("verifier must be a Verifier or KeyRegistry")
        if not isinstance(approved_policy_version, str) or not approved_policy_version:
            raise ValueError("approved_policy_version must be a non-empty string")
        if not isinstance(approved_health_policy_id, str) or not approved_health_policy_id:
            raise ValueError("approved_health_policy_id must be a non-empty string")
        self._approved_policy_version = approved_policy_version
        self._approved_health_policy_id = approved_health_policy_id

    def verify_release(self, release, expected_job_id: str | None = None) -> tuple[bool, tuple[str, ...]]:
        """Re-check signature, digest, policy, health summary and job binding."""
        from .gate import ApprovedRelease  # local import avoids a module cycle

        reasons: list[str] = []
        if not isinstance(release, ApprovedRelease):
            return False, ("invalid_release_object",)
        evidence = release.evidence
        if not isinstance(evidence, EvidenceRecord):
            return False, ("malformed_evidence",)
        if not isinstance(release.payload, (bytes, bytearray)):
            reasons.append("malformed_payload")
        else:
            payload = bytes(release.payload)
            if not hmac.compare_digest(hashlib.sha256(payload).digest(), evidence.payload_digest):
                reasons.append("payload_digest_mismatch")
            if len(payload) != evidence.sample_count:
                reasons.append("sample_count_mismatch")
        try:
            authenticated, key_reason = self._keys.authenticate(
                evidence.key_id, signing_message(evidence), release.signature
            )
        except Exception:
            authenticated, key_reason = False, "invalid_evidence_authentication"
        if not authenticated:
            reasons.append(key_reason or "invalid_evidence_authentication")
        if evidence.policy_version != self._approved_policy_version:
            reasons.append("policy_version_mismatch")
        if evidence.health.policy_id != self._approved_health_policy_id:
            reasons.append("health_policy_mismatch")
        if evidence.health.passed is not True:
            reasons.append("health_not_passed")
        if expected_job_id is not None and evidence.job_id != expected_job_id:
            reasons.append("job_id_mismatch")
        return (len(reasons) == 0), tuple(reasons)

    def submit(self, release, *, expected_job_id: str | None = None) -> dict:
        ok, reasons = self.verify_release(release, expected_job_id)
        if not ok:
            return {"consumer": self.consumer_name, "status": "REJECTED", "reasons": list(reasons)}
        return self._consume(release)

    def _consume(self, release) -> dict:  # pragma: no cover - abstract
        raise NotImplementedError


class MockVerifiedConsumer(VerifiedWorkflowConsumer):
    """Verifying stand-in consumer used when Qiskit is not installed."""

    consumer_name = "MOCK_VERIFIED_WORKFLOW"

    def _consume(self, release) -> dict:
        evidence = release.evidence
        return {
            "consumer": self.consumer_name,
            "status": "SUBMITTED",
            "job_id": evidence.job_id,
            "batch_id": evidence.batch_id,
            "evidence_id": evidence.evidence_id.hex(),
            "counter": evidence.counter,
            "received_bytes": len(release.payload),
        }


class QiskitWorkflowConsumer(VerifiedWorkflowConsumer):
    """Qiskit statevector-simulator workflow consuming only verified releases.

    The released batch digest seeds the simulator and the payload bytes set
    rotation angles of a small parameterised circuit. This demonstrates the
    consumer interface; it does not establish photonic or quantum randomness.
    """

    consumer_name = "QISKIT_STATEVECTOR_SIMULATOR"

    def __init__(
        self,
        verifier: Verifier | KeyRegistry,
        approved_policy_version: str,
        approved_health_policy_id: str = HEALTH_POLICY_ID,
        *,
        shots: int = 1024,
        num_qubits: int = 3,
    ):
        super().__init__(verifier, approved_policy_version, approved_health_policy_id)
        if not isinstance(shots, int) or isinstance(shots, bool) or shots <= 0:
            raise ValueError("shots must be a positive int")
        if not isinstance(num_qubits, int) or isinstance(num_qubits, bool) or not (1 <= num_qubits <= 10):
            raise ValueError("num_qubits must be an int between 1 and 10")
        self._shots = shots
        self._num_qubits = num_qubits

    def _consume(self, release) -> dict:
        try:
            from qiskit import QuantumCircuit
            from qiskit.primitives import StatevectorSampler
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError('Qiskit is not installed. Install with: pip install -e ".[qiskit]"') from exc

        evidence = release.evidence
        payload = bytes(release.payload)
        seed = int.from_bytes(
            hashlib.sha256(b"pea-qiskit-seed-v0.3\x00" + evidence.payload_digest).digest()[:8], "big"
        )
        circuit = QuantumCircuit(self._num_qubits, self._num_qubits)
        pool = payload if payload else b"\x00"
        for qubit in range(self._num_qubits):
            circuit.h(qubit)
        for qubit in range(self._num_qubits):
            angle = (pool[qubit % len(pool)] / 256.0) * 6.283185307179586
            circuit.rz(angle, qubit)
        for qubit in range(self._num_qubits - 1):
            circuit.cx(qubit, qubit + 1)
        circuit.measure(range(self._num_qubits), range(self._num_qubits))

        result = StatevectorSampler(seed=seed).run([circuit], shots=self._shots).result()
        counts = result[0].data.c.get_counts()
        return {
            "consumer": self.consumer_name,
            "status": "SIMULATED",
            "job_id": evidence.job_id,
            "batch_id": evidence.batch_id,
            "evidence_id": evidence.evidence_id.hex(),
            "counter": evidence.counter,
            "shots": self._shots,
            "seed": seed,
            "counts": dict(sorted(counts.items())),
            "note": "Qiskit statevector simulation is a workflow-consumer demonstration only; it is not evidence of quantum entropy.",
        }
