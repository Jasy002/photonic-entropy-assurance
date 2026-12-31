"""Fail-closed release gate with explicit state transitions (evidence protocol v0.3).

State flow per request:
    WAIT_REQUEST -> CAPTURE_BATCH -> CHECK_HEALTH -> VERIFY_EVIDENCE
                 -> CHECK_FRESHNESS_AND_JOB -> RELEASE | DENY -> WAIT_REQUEST

Boot / fault flow:
    BOOT -> SELF_CHECK -> WAIT_REQUEST | FAULT
    FAULT -> RECOVER (authorised token) -> SELF_CHECK -> WAIT_REQUEST | FAULT

Policy denials for an individual bad request return to WAIT_REQUEST (the request
is blocked and nothing is consumed). Internal, persistence or audit failures
latch sticky FAULT and require an authorised recovery token plus self-check.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import threading
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from .audit import AuditError, AuditLogger
from .checkpoint import CheckpointError, verify_anchor_file
from .health_policy import HEALTH_POLICY_ID, HealthAssessment, health_report_digest
from .keyring import KeyLifecycleError, KeyRegistry
from .keys import ED25519_SIGNATURE_LEN, Verifier
from .ledger import FreshnessLedger, LedgerError
from .protocol import EvidenceRecord, signing_message


class GateState(str, Enum):
    BOOT = "BOOT"
    SELF_CHECK = "SELF_CHECK"
    WAIT_REQUEST = "WAIT_REQUEST"
    CAPTURE_BATCH = "CAPTURE_BATCH"
    CHECK_HEALTH = "CHECK_HEALTH"
    VERIFY_EVIDENCE = "VERIFY_EVIDENCE"
    CHECK_FRESHNESS_AND_JOB = "CHECK_FRESHNESS_AND_JOB"
    RELEASE = "RELEASE"
    DENY = "DENY"
    FAULT = "FAULT"
    RECOVER = "RECOVER"


@dataclass(frozen=True)
class ApprovedRelease:
    """Only the gate mints this value object; consumers re-verify it independently."""

    payload: bytes
    evidence: EvidenceRecord
    signature: bytes
    gate_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.payload, bytes):
            raise TypeError("payload must be immutable bytes")
        if not isinstance(self.evidence, EvidenceRecord):
            raise TypeError("evidence must be an EvidenceRecord")
        if not isinstance(self.signature, bytes) or len(self.signature) != ED25519_SIGNATURE_LEN:
            raise ValueError("signature must be 64 bytes")
        if not isinstance(self.gate_id, str) or not self.gate_id:
            raise ValueError("gate_id must be a non-empty string")


@dataclass(frozen=True)
class Decision:
    accepted: bool
    reasons: tuple[str, ...]
    state: GateState
    release: ApprovedRelease | None = None


class ReleaseGate:
    def __init__(
        self,
        verifier: Verifier | KeyRegistry,
        ledger: FreshnessLedger,
        *,
        approved_policy_version: str,
        approved_health_policy_id: str = HEALTH_POLICY_ID,
        approved_configuration_ids: frozenset[str] | set[str] | None = None,
        approved_calibration_ids: frozenset[str] | set[str] | None = None,
        gate_id: str = "pea-gate-001",
        recovery_token: bytes | None = None,
        audit_logger: AuditLogger | None = None,
        audit_anchor_path: str | os.PathLike | None = None,
        audit_anchor_verifier: Verifier | None = None,
    ):
        if isinstance(verifier, Verifier):
            key_registry = KeyRegistry.from_verifier(verifier)
        elif isinstance(verifier, KeyRegistry):
            key_registry = verifier
        else:
            raise TypeError("verifier must be a Verifier or KeyRegistry")
        if not isinstance(ledger, FreshnessLedger):
            raise TypeError("ledger must be a FreshnessLedger")
        if not isinstance(approved_policy_version, str) or not approved_policy_version:
            raise ValueError("approved_policy_version must be a non-empty string")
        if not isinstance(approved_health_policy_id, str) or not approved_health_policy_id:
            raise ValueError("approved_health_policy_id must be a non-empty string")
        if not isinstance(gate_id, str) or not gate_id:
            raise ValueError("gate_id must be a non-empty string")
        if recovery_token is not None and (not isinstance(recovery_token, (bytes, bytearray)) or not recovery_token):
            raise ValueError("recovery_token must be non-empty bytes or None")
        if (audit_anchor_path is None) != (audit_anchor_verifier is None):
            raise ValueError("audit_anchor_path and audit_anchor_verifier must be provided together")
        anchor_path: Path | None = None
        if audit_anchor_path is not None:
            if not isinstance(audit_anchor_verifier, Verifier):
                raise TypeError("audit_anchor_verifier must be a Verifier")
            if not isinstance(audit_anchor_path, (str, os.PathLike)) or not str(audit_anchor_path):
                raise ValueError("audit_anchor_path must be a non-empty path")
            anchor_path = Path(audit_anchor_path)
        self._keys = key_registry
        self._ledger = ledger
        self._approved_policy_version = approved_policy_version
        self._approved_health_policy_id = approved_health_policy_id
        self._approved_configuration_ids = self._normalize_optional_set(approved_configuration_ids, "approved_configuration_ids")
        self._approved_calibration_ids = self._normalize_optional_set(approved_calibration_ids, "approved_calibration_ids")
        self._gate_id = gate_id
        self._recovery_token = bytes(recovery_token) if recovery_token is not None else None
        self._audit = audit_logger if audit_logger is not None else AuditLogger(None)
        self._anchor_path = anchor_path
        self._anchor_verifier = audit_anchor_verifier if anchor_path is not None else None
        self._lock = threading.RLock()
        self._state = GateState.BOOT

    @staticmethod
    def _normalize_optional_set(values, name: str) -> frozenset[str] | None:
        if values is None:
            return None
        try:
            normalized = frozenset(values)
        except TypeError as exc:
            raise TypeError(f"{name} must be an iterable of non-empty strings") from exc
        if not normalized or not all(isinstance(v, str) and v for v in normalized):
            raise ValueError(f"{name} must contain non-empty strings")
        return normalized

    # ------------------------------------------------------------------ state

    @property
    def state(self) -> GateState:
        with self._lock:
            return self._state

    @property
    def gate_id(self) -> str:
        return self._gate_id

    @property
    def last_counter(self) -> int:
        with self._lock:
            return self._ledger.last_counter

    @property
    def key_registry(self) -> KeyRegistry:
        return self._keys

    @property
    def audit_anchor_path(self) -> Path | None:
        return self._anchor_path

    def _log(self, event: str, **fields) -> bool:
        """Write an audit event; returns False instead of raising on audit failure."""
        try:
            self._audit.log(event, gate_id=self._gate_id, **fields)
            return True
        except Exception:
            return False

    def _fault(self, reason: str, **fields) -> None:
        self._state = GateState.FAULT
        self._log("fault", reason=reason, **fields)

    def _check_audit_anchor(self) -> bool:
        """Verify the configured signed audit/ledger anchor against current state."""
        if self._anchor_path is None or self._anchor_verifier is None:
            return True
        try:
            verify_anchor_file(
                self._anchor_path,
                self._anchor_verifier,
                audit=self._audit,
                ledger=self._ledger,
            )
        except (CheckpointError, AuditError) as exc:
            self._fault("audit_anchor_failure", detail=str(exc))
            return False
        return True

    # ------------------------------------------------------------- lifecycle

    def self_check(self) -> bool:
        """Run startup checks: audit chain, trusted keys, policy configured, ledger loadable."""
        with self._lock:
            if self._state == GateState.FAULT:
                self._log("self_check_refused_fault_state")
                return False
            self._state = GateState.SELF_CHECK
            try:
                self._audit.verify()
            except AuditError as exc:
                self._fault("audit_integrity_failure", detail=str(exc))
                return False
            try:
                self._keys.reload()
            except KeyLifecycleError as exc:
                self._fault("key_registry_unavailable", detail=str(exc))
                return False
            if not self._log("self_check_started"):
                self._state = GateState.FAULT
                return False
            try:
                self._ledger.reload()
            except LedgerError as exc:
                self._fault("ledger_unavailable", detail=str(exc))
                return False
            if not self._check_audit_anchor():
                return False
            if not self._keys.has_trusted_key:
                self._fault("no_trusted_keys")
                return False
            if not self._approved_policy_version or not self._approved_health_policy_id:
                self._fault("configuration_incomplete")
                return False
            self._state = GateState.WAIT_REQUEST
            if not self._log(
                "self_check_passed",
                policy_version=self._approved_policy_version,
                health_policy_id=self._approved_health_policy_id,
                key_id=self._keys.active_key_id,
                trusted_key_ids=list(self._keys.trusted_key_ids),
                last_counter=self._ledger.last_counter,
            ):
                self._state = GateState.FAULT
                return False
            return True

    def reset(self) -> GateState:
        """Software reset: return to BOOT so self_check must run again. FAULT is sticky."""
        with self._lock:
            if self._state == GateState.FAULT:
                self._log("reset_ignored_in_fault_state")
                return self._state
            self._state = GateState.BOOT
            self._log("reset")
            return self._state

    def recover(self, clear_token: bytes) -> bool:
        """Authorised fault clear; reruns startup checks. Only valid from FAULT."""
        with self._lock:
            if self._state != GateState.FAULT:
                return False
            self._state = GateState.RECOVER
            self._log("recovery_attempted")
            token_ok = (
                self._recovery_token is not None
                and isinstance(clear_token, (bytes, bytearray))
                and hmac.compare_digest(bytes(clear_token), self._recovery_token)
            )
            if not token_ok:
                self._fault("recovery_not_authorised")
                return False
            try:
                self._audit.verify()
            except AuditError as exc:
                self._fault("audit_integrity_failure", detail=str(exc))
                return False
            try:
                self._keys.reload()
            except KeyLifecycleError as exc:
                self._fault("key_registry_unavailable", detail=str(exc))
                return False
            try:
                self._ledger.reload()
            except LedgerError as exc:
                self._fault("ledger_unavailable", detail=str(exc))
                return False
            if not self._check_audit_anchor():
                return False
            if not self._keys.has_trusted_key:
                self._fault("no_trusted_keys")
                return False
            self._state = GateState.WAIT_REQUEST
            if not self._log(
                "recovered",
                last_counter=self._ledger.last_counter,
                policy_version=self._approved_policy_version,
                key_id=self._keys.active_key_id,
                trusted_key_ids=list(self._keys.trusted_key_ids),
            ):
                self._state = GateState.FAULT
                return False
            return True

    # -------------------------------------------------------------- key lifecycle

    def rotate_key(self, verifier: Verifier) -> bool:
        """Retire the current active key and activate ``verifier`` (live, audited).

        The ledger and audit chain are not reset. Evidence signed by a retired
        key remains verifiable until that key is revoked or removed.
        """
        if not isinstance(verifier, Verifier):
            raise TypeError("verifier must be a Verifier")
        with self._lock:
            if self._state == GateState.FAULT:
                self._log("key_change_refused_fault_state", operation="rotate")
                return False
            try:
                previous_key_id = self._keys.rotate(verifier)
            except KeyLifecycleError as exc:
                if not self._log("key_change_rejected", operation="rotate", reason=str(exc)):
                    self._state = GateState.FAULT
                return False
            if not self._log(
                "key_rotated",
                previous_key_id=previous_key_id,
                key_id=verifier.key_id,
                active_key_id=self._keys.active_key_id,
                trusted_key_ids=list(self._keys.trusted_key_ids),
            ):
                self._state = GateState.FAULT
                return False
            return True

    def revoke_key(self, key_id: str) -> bool:
        """Revoke a known key (active or retired); live, audited and terminal."""
        if not isinstance(key_id, str) or not key_id:
            raise ValueError("key_id must be a non-empty string")
        with self._lock:
            if self._state == GateState.FAULT:
                self._log("key_change_refused_fault_state", operation="revoke")
                return False
            try:
                self._keys.revoke(key_id)
            except KeyLifecycleError as exc:
                if not self._log("key_change_rejected", operation="revoke", key_id=key_id, reason=str(exc)):
                    self._state = GateState.FAULT
                return False
            if not self._log(
                "key_revoked",
                key_id=key_id,
                active_key_id=self._keys.active_key_id,
                trusted_key_ids=list(self._keys.trusted_key_ids),
            ):
                self._state = GateState.FAULT
                return False
            return True

    def remove_key(self, key_id: str) -> bool:
        """Mark a known trusted key unavailable at runtime; live, audited and terminal."""
        if not isinstance(key_id, str) or not key_id:
            raise ValueError("key_id must be a non-empty string")
        with self._lock:
            if self._state == GateState.FAULT:
                self._log("key_change_refused_fault_state", operation="remove")
                return False
            try:
                self._keys.remove(key_id)
            except KeyLifecycleError as exc:
                if not self._log("key_change_rejected", operation="remove", key_id=key_id, reason=str(exc)):
                    self._state = GateState.FAULT
                return False
            if not self._log(
                "key_removed",
                key_id=key_id,
                active_key_id=self._keys.active_key_id,
                trusted_key_ids=list(self._keys.trusted_key_ids),
            ):
                self._state = GateState.FAULT
                return False
            return True

    # -------------------------------------------------------------- requests

    def authorize(self, batch, health_report, evidence, signature, expected_job_id) -> Decision:
        with self._lock:
            if self._state == GateState.FAULT:
                self._log("denied", reasons=["gate_faulted"])
                return Decision(False, ("gate_faulted",), GateState.FAULT)
            if self._state != GateState.WAIT_REQUEST:
                self._log("denied", reasons=["self_check_required"])
                return Decision(False, ("self_check_required",), self._state)
            try:
                return self._authorize_locked(batch, health_report, evidence, signature, expected_job_id)
            except Exception as exc:  # fail closed on any unexpected internal error
                self._state = GateState.FAULT
                self._log("fault", reason="internal_error", detail=f"{type(exc).__name__}: {exc}")
                return Decision(False, ("internal_error",), GateState.FAULT)

    def _evidence_fields(self, evidence) -> dict:
        if not isinstance(evidence, EvidenceRecord):
            return {}
        return {
            "evidence_id": evidence.evidence_id.hex(),
            "batch_id": evidence.batch_id,
            "job_id": evidence.job_id,
            "counter": evidence.counter,
            "policy_version": evidence.policy_version,
            "key_id": evidence.key_id,
        }

    def _deny(self, reasons: list[str] | tuple[str, ...], evidence=None) -> Decision:
        reasons_tuple = tuple(reasons)
        self._state = GateState.DENY
        logged = self._log("denied", reasons=list(reasons_tuple), **self._evidence_fields(evidence))
        self._state = GateState.WAIT_REQUEST
        if not logged:
            self._state = GateState.FAULT
            return Decision(False, reasons_tuple + ("audit_log_failed",), GateState.FAULT)
        return Decision(False, reasons_tuple, GateState.WAIT_REQUEST)

    def _authorize_locked(self, batch, health_report, evidence, signature, expected_job_id) -> Decision:
        reasons: list[str] = []

        # ---- CAPTURE_BATCH: request shape --------------------------------
        self._state = GateState.CAPTURE_BATCH
        payload = getattr(batch, "payload", None)
        batch_id = getattr(batch, "batch_id", None)
        batch_job_id = getattr(batch, "job_id", None)
        if (
            not isinstance(payload, (bytes, bytearray))
            or not isinstance(batch_id, str)
            or not batch_id
            or not isinstance(batch_job_id, str)
            or not batch_job_id
            or not isinstance(expected_job_id, str)
            or not expected_job_id
        ):
            return self._deny(["malformed_batch_or_job"], evidence)
        payload_bytes = bytes(payload)

        if not isinstance(evidence, EvidenceRecord):
            return self._deny(["malformed_evidence"], evidence)

        # ---- CHECK_HEALTH -------------------------------------------------
        self._state = GateState.CHECK_HEALTH
        if not isinstance(health_report, HealthAssessment):
            reasons.append("malformed_health_report")
        else:
            if health_report.passed is not True:
                reasons.append("health_check_failed")
            try:
                report_digest = health_report_digest(health_report, evidence.health.policy_id)
            except Exception:
                report_digest = None
                reasons.append("malformed_health_report")
            if report_digest is not None and not hmac.compare_digest(report_digest, evidence.health.report_digest):
                reasons.append("health_report_digest_mismatch")
            if health_report.policy_id != self._approved_health_policy_id:
                reasons.append("health_policy_mismatch")
        if evidence.health.policy_id != self._approved_health_policy_id and "health_policy_mismatch" not in reasons:
            reasons.append("health_policy_mismatch")
        if evidence.health.passed is not True:
            reasons.append("evidence_reports_health_failure")

        # ---- VERIFY_EVIDENCE: signature + binding ------------------------
        self._state = GateState.VERIFY_EVIDENCE
        authenticated, key_reason = self._keys.authenticate(
            evidence.key_id, signing_message(evidence), signature
        )
        if not authenticated:
            reasons.append(key_reason or "invalid_evidence_authentication")
        if evidence.batch_id != batch_id:
            reasons.append("batch_id_mismatch")
        if evidence.job_id != expected_job_id or batch_job_id != expected_job_id:
            reasons.append("job_id_mismatch")
        if evidence.policy_version != self._approved_policy_version:
            reasons.append("policy_version_mismatch")
        if not hmac.compare_digest(hashlib.sha256(payload_bytes).digest(), evidence.payload_digest):
            reasons.append("payload_digest_mismatch")
        if evidence.sample_count != len(payload_bytes):
            reasons.append("sample_count_mismatch")
        if self._approved_configuration_ids is not None and evidence.configuration_id not in self._approved_configuration_ids:
            reasons.append("configuration_not_approved")
        if self._approved_calibration_ids is not None and evidence.calibration_id not in self._approved_calibration_ids:
            reasons.append("calibration_not_approved")

        # ---- CHECK_FRESHNESS_AND_JOB: persistent ledger (read-only) ------
        self._state = GateState.CHECK_FRESHNESS_AND_JOB
        evidence_id_hex = evidence.evidence_id.hex()
        if not self._ledger.is_fresh(evidence.counter, batch_id=evidence.batch_id, evidence_id_hex=evidence_id_hex):
            if evidence.counter <= self._ledger.last_counter:
                reasons.append("stale_or_replayed_counter")
            if self._ledger.batch_consumed(evidence.batch_id):
                reasons.append("replayed_batch_id")
            if self._ledger.evidence_consumed(evidence_id_hex):
                reasons.append("replayed_evidence_id")

        if reasons:
            return self._deny(reasons, evidence)

        # ---- RELEASE: commit freshness state, then mint release object ---
        self._state = GateState.RELEASE
        try:
            self._ledger.commit(evidence.counter, batch_id=evidence.batch_id, evidence_id_hex=evidence_id_hex)
        except LedgerError as exc:
            self._fault("ledger_commit_failed", detail=str(exc), evidence_id=evidence_id_hex, batch_id=evidence.batch_id)
            return Decision(False, ("ledger_commit_failed",), GateState.FAULT)

        try:
            release = ApprovedRelease(
                payload=payload_bytes,
                evidence=evidence,
                signature=bytes(signature),
                gate_id=self._gate_id,
            )
        except (TypeError, ValueError) as exc:
            self._fault("release_construction_failed", detail=f"{type(exc).__name__}: {exc}")
            return Decision(False, ("release_construction_failed",), GateState.FAULT)

        if not self._log(
            "released",
            evidence_id=evidence_id_hex,
            batch_id=evidence.batch_id,
            job_id=evidence.job_id,
            counter=evidence.counter,
            policy_version=evidence.policy_version,
            key_id=evidence.key_id,
        ):
            self._state = GateState.FAULT
            return Decision(False, ("audit_log_failed",), GateState.FAULT)

        self._state = GateState.WAIT_REQUEST
        return Decision(True, (), GateState.WAIT_REQUEST, release=release)
