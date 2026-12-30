"""Fail-closed release controller for the MVP.

Release is permitted only when every policy predicate holds; any missing,
malformed, stale or unverifiable input is denied with explicit reason codes.
Replay state is in-memory for this milestone (see README limitations).
"""
from __future__ import annotations

from .provenance import Evidence, sha256_hex, verify_evidence

DEFAULT_POLICY_VERSION = "demo-v1"


class ReleaseController:
    def __init__(self, key: bytes, approved_policy_version: str = DEFAULT_POLICY_VERSION):
        if not key:
            raise ValueError("key must not be empty")
        self._key = key
        self._approved_policy_version = approved_policy_version
        self._last_counter = 0
        self._consumed_batch_ids: set[str] = set()

    def authorize(self, batch, health_report, evidence, signature, expected_job_id):
        if not isinstance(evidence, Evidence):
            return {"accepted": False, "reasons": ["malformed_evidence"]}

        reasons = []

        if not health_report.passed:
            reasons.append("health_check_failed")
        if not evidence.health_passed:
            reasons.append("evidence_reports_health_failure")
        if evidence.job_id != expected_job_id or batch.job_id != expected_job_id:
            reasons.append("job_id_mismatch")
        if evidence.batch_id != batch.batch_id:
            reasons.append("batch_id_mismatch")
        if evidence.policy_version != self._approved_policy_version:
            reasons.append("policy_version_mismatch")
        if evidence.payload_sha256 != sha256_hex(batch.payload):
            reasons.append("payload_digest_mismatch")
        if not verify_evidence(evidence, signature, self._key):
            reasons.append("invalid_evidence_authentication")
        if (
            not isinstance(evidence.counter, int)
            or isinstance(evidence.counter, bool)
            or evidence.counter <= self._last_counter
        ):
            reasons.append("stale_or_replayed_counter")
        if evidence.batch_id in self._consumed_batch_ids:
            reasons.append("replayed_batch_id")

        accepted = len(reasons) == 0
        if accepted:
            self._last_counter = evidence.counter
            self._consumed_batch_ids.add(evidence.batch_id)

        return {"accepted": accepted, "reasons": reasons}
