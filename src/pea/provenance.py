"""Batch integrity and evidence authentication for the controlled MVP prototype.

MVP scope: HMAC-SHA-256 using a shared demo key. HMAC is a keyed message
authentication code, not a digital signature. The research protocol specified
in docs/plan/BEST_RESEARCH_PLAN.md replaces it with Ed25519 over a canonical,
versioned evidence record once the protocol milestone is reached.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Evidence:
    source_label: str
    batch_id: str
    job_id: str
    counter: int
    payload_sha256: str
    policy_version: str
    health_passed: bool


def sha256_hex(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def build_evidence(batch, health_report, counter: int, policy_version: str = "demo-v1") -> Evidence:
    return Evidence(
        source_label=batch.source_label,
        batch_id=batch.batch_id,
        job_id=batch.job_id,
        counter=counter,
        payload_sha256=sha256_hex(batch.payload),
        policy_version=policy_version,
        health_passed=health_report.passed,
    )


def sign_evidence(evidence: Evidence, key: bytes) -> str:
    message = canonical_bytes(asdict(evidence))
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def verify_evidence(evidence: Evidence, signature: str, key: bytes) -> bool:
    """Return True only for a well-formed, valid MAC; never raise on bad input."""
    if not isinstance(key, (bytes, bytearray)) or not key:
        return False
    if not isinstance(signature, str):
        return False
    try:
        expected = sign_evidence(evidence, key)
        return hmac.compare_digest(expected, signature)
    except (AttributeError, TypeError, ValueError):
        return False
