"""Evidence protocol v0.2: canonical encoding and Ed25519 authentication.

Design (see docs/protocol/EVIDENCE_PROTOCOL_V0_2.md):

* Evidence records are encoded as deterministic CBOR (RFC 8949 section 4.2)
  using the vetted ``cbor2`` library in canonical mode.
* ``evidence_id`` is the first 16 bytes of
  SHA-256("pea-evidence-id-v0.2\\x00" || canonical(body without evidence_id)).
* Signature message = b"pea-evidence-v0.2\\x00" || SHA-256(canonical(record)).
* Ed25519 signing/verification is delegated to ``cryptography``; this module
  implements only the record format and binding rules, not cryptography.
* The health field binds the signed *summary* of the full HealthReport
  (integer counts + reasons + policy id), not a bare boolean.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

import cbor2

from .health import DEMO_HEALTH_POLICY_ID, HealthReport
from .keys import Signer, Verifier

SCHEMA_VERSION = "pea-evidence/0.2"
SIGNING_DOMAIN = b"pea-evidence-v0.2\x00"
EVIDENCE_ID_DOMAIN = b"pea-evidence-id-v0.2\x00"
HEALTH_POLICY_ID = DEMO_HEALTH_POLICY_ID
DEFAULT_POLICY_VERSION = "demo-v1"

DIGEST_LEN = 32
EVIDENCE_ID_LEN = 16
_KEY_ID_RE = re.compile(r"^[0-9a-f]{16}$")

_RECORD_FIELDS = frozenset(
    {
        "schema_version",
        "evidence_id",
        "source_id",
        "acquisition_id",
        "configuration_id",
        "calibration_id",
        "controller_id",
        "firmware_digest",
        "batch_id",
        "job_id",
        "sample_count",
        "payload_digest",
        "raw_digest",
        "health",
        "counter",
        "timestamp",
        "policy_version",
        "key_id",
    }
)
_HEALTH_FIELDS = frozenset({"passed", "policy_id", "report_digest"})


class ProtocolError(ValueError):
    """Raised when an evidence record or health summary violates the schema."""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolError(message)


def _require_nonempty_text(value: object, name: str) -> str:
    _require(isinstance(value, str) and len(value) > 0, f"{name} must be a non-empty string")
    return value  # type: ignore[return-value]


def _require_bytes(value: object, name: str, length: int | None = None) -> bytes:
    _require(isinstance(value, bytes), f"{name} must be bytes")
    if length is not None:
        _require(len(value) == length, f"{name} must be exactly {length} bytes")  # type: ignore[arg-type]
    return value  # type: ignore[return-value]


def health_report_digest(report: HealthReport, policy_id: str = HEALTH_POLICY_ID) -> bytes:
    """SHA-256 over canonical CBOR of integer counts, flags, reasons and policy id."""
    _require_nonempty_text(policy_id, "policy_id")
    if not isinstance(report, HealthReport):
        raise ProtocolError("report must be a HealthReport")
    _require(isinstance(report.passed, bool), "report.passed must be bool")
    _require(_is_int(report.sample_count) and report.sample_count >= 0, "report.sample_count must be a non-negative int")
    for name in ("unique_count", "saturation_count", "repeated_adjacent_count"):
        value = getattr(report, name)
        _require(_is_int(value) and value >= 0, f"report.{name} must be a non-negative int")
    reasons = report.reasons
    _require(isinstance(reasons, tuple) and all(isinstance(r, str) for r in reasons), "report.reasons must be a tuple of str")
    body = {
        "policy_id": policy_id,
        "passed": report.passed,
        "sample_count": report.sample_count,
        "unique_count": report.unique_count,
        "saturation_count": report.saturation_count,
        "repeated_adjacent_count": report.repeated_adjacent_count,
        "reasons": list(reasons),
    }
    return hashlib.sha256(cbor2.dumps(body, canonical=True)).digest()


@dataclass(frozen=True)
class HealthSummary:
    passed: bool
    policy_id: str
    report_digest: bytes

    def __post_init__(self) -> None:
        _require(isinstance(self.passed, bool), "health.passed must be bool")
        _require_nonempty_text(self.policy_id, "health.policy_id")
        _require_bytes(self.report_digest, "health.report_digest", DIGEST_LEN)


def make_health_summary(report: HealthReport, policy_id: str = HEALTH_POLICY_ID) -> HealthSummary:
    return HealthSummary(
        passed=report.passed,
        policy_id=policy_id,
        report_digest=health_report_digest(report, policy_id),
    )


@dataclass(frozen=True)
class EvidenceContext:
    """Approved identity/configuration metadata bound into each evidence record."""

    source_id: str
    acquisition_id: str
    configuration_id: str
    calibration_id: str
    controller_id: str
    firmware_digest: bytes
    policy_version: str = DEFAULT_POLICY_VERSION

    def __post_init__(self) -> None:
        for name in ("source_id", "acquisition_id", "configuration_id", "calibration_id", "controller_id", "policy_version"):
            _require_nonempty_text(getattr(self, name), name)
        _require_bytes(self.firmware_digest, "firmware_digest", DIGEST_LEN)


@dataclass(frozen=True)
class EvidenceRecord:
    schema_version: str
    evidence_id: bytes
    source_id: str
    acquisition_id: str
    configuration_id: str
    calibration_id: str
    controller_id: str
    firmware_digest: bytes
    batch_id: str
    job_id: str
    sample_count: int
    payload_digest: bytes
    raw_digest: bytes | None
    health: HealthSummary
    counter: int
    timestamp: int | None
    policy_version: str
    key_id: str

    def __post_init__(self) -> None:
        _require(self.schema_version == SCHEMA_VERSION, f"schema_version must be {SCHEMA_VERSION!r}")
        _require_bytes(self.evidence_id, "evidence_id", EVIDENCE_ID_LEN)
        for name in (
            "source_id",
            "acquisition_id",
            "configuration_id",
            "calibration_id",
            "controller_id",
            "batch_id",
            "job_id",
            "policy_version",
        ):
            _require_nonempty_text(getattr(self, name), name)
        _require_bytes(self.firmware_digest, "firmware_digest", DIGEST_LEN)
        _require(_is_int(self.sample_count) and self.sample_count >= 0, "sample_count must be a non-negative int")
        _require_bytes(self.payload_digest, "payload_digest", DIGEST_LEN)
        if self.raw_digest is not None:
            _require_bytes(self.raw_digest, "raw_digest", DIGEST_LEN)
        if not isinstance(self.health, HealthSummary):
            raise ProtocolError("health must be a HealthSummary")
        _require(_is_int(self.counter) and self.counter >= 1, "counter must be a positive int")
        if self.timestamp is not None:
            _require(_is_int(self.timestamp) and self.timestamp >= 0, "timestamp must be None or a non-negative int")
        _require(
            isinstance(self.key_id, str) and _KEY_ID_RE.fullmatch(self.key_id) is not None,
            "key_id must be 16 lowercase hex characters",
        )


def _body_without_id(record: EvidenceRecord) -> dict:
    return {
        "schema_version": record.schema_version,
        "source_id": record.source_id,
        "acquisition_id": record.acquisition_id,
        "configuration_id": record.configuration_id,
        "calibration_id": record.calibration_id,
        "controller_id": record.controller_id,
        "firmware_digest": record.firmware_digest,
        "batch_id": record.batch_id,
        "job_id": record.job_id,
        "sample_count": record.sample_count,
        "payload_digest": record.payload_digest,
        "raw_digest": record.raw_digest,
        "health": {
            "passed": record.health.passed,
            "policy_id": record.health.policy_id,
            "report_digest": record.health.report_digest,
        },
        "counter": record.counter,
        "timestamp": record.timestamp,
        "policy_version": record.policy_version,
        "key_id": record.key_id,
    }


def _compute_evidence_id(body: dict) -> bytes:
    return hashlib.sha256(EVIDENCE_ID_DOMAIN + cbor2.dumps(body, canonical=True)).digest()[:EVIDENCE_ID_LEN]


def build_evidence_record(
    batch,
    health_report: HealthReport,
    counter: int,
    context: EvidenceContext,
    key_id: str,
    *,
    timestamp: int | None = None,
    raw_digest: bytes | None = None,
    health_policy_id: str = HEALTH_POLICY_ID,
) -> EvidenceRecord:
    """Construct a v0.2 evidence record over the exact batch payload bytes."""
    if not isinstance(context, EvidenceContext):
        raise ProtocolError("context must be an EvidenceContext")
    if not isinstance(health_report, HealthReport):
        raise ProtocolError("health_report must be a HealthReport")
    _require(_is_int(counter) and counter >= 1, "counter must be a positive int")
    _require(isinstance(key_id, str) and _KEY_ID_RE.fullmatch(key_id) is not None, "key_id must be 16 lowercase hex characters")

    payload = getattr(batch, "payload", None)
    if not isinstance(payload, (bytes, bytearray)):
        raise ProtocolError("batch.payload must be bytes")
    payload = bytes(payload)
    batch_id = _require_nonempty_text(getattr(batch, "batch_id", None), "batch.batch_id")
    job_id = _require_nonempty_text(getattr(batch, "job_id", None), "batch.job_id")

    summary = make_health_summary(health_report, health_policy_id)

    body = {
        "schema_version": SCHEMA_VERSION,
        "source_id": context.source_id,
        "acquisition_id": context.acquisition_id,
        "configuration_id": context.configuration_id,
        "calibration_id": context.calibration_id,
        "controller_id": context.controller_id,
        "firmware_digest": context.firmware_digest,
        "batch_id": batch_id,
        "job_id": job_id,
        "sample_count": len(payload),
        "payload_digest": hashlib.sha256(payload).digest(),
        "raw_digest": raw_digest,
        "health": {
            "passed": summary.passed,
            "policy_id": summary.policy_id,
            "report_digest": summary.report_digest,
        },
        "counter": counter,
        "timestamp": timestamp,
        "policy_version": context.policy_version,
        "key_id": key_id,
    }
    evidence_id = _compute_evidence_id(body)
    return EvidenceRecord(
        schema_version=SCHEMA_VERSION,
        evidence_id=evidence_id,
        source_id=context.source_id,
        acquisition_id=context.acquisition_id,
        configuration_id=context.configuration_id,
        calibration_id=context.calibration_id,
        controller_id=context.controller_id,
        firmware_digest=context.firmware_digest,
        batch_id=batch_id,
        job_id=job_id,
        sample_count=len(payload),
        payload_digest=body["payload_digest"],
        raw_digest=raw_digest,
        health=summary,
        counter=counter,
        timestamp=timestamp,
        policy_version=context.policy_version,
        key_id=key_id,
    )


def evidence_to_map(record: EvidenceRecord) -> dict:
    if not isinstance(record, EvidenceRecord):
        raise ProtocolError("record must be an EvidenceRecord")
    body = _body_without_id(record)
    body["evidence_id"] = record.evidence_id
    return body


def canonical_record_bytes(record: EvidenceRecord) -> bytes:
    """Deterministic CBOR (RFC 8949 section 4.2) encoding of the evidence record."""
    return cbor2.dumps(evidence_to_map(record), canonical=True)


def signing_message(record: EvidenceRecord) -> bytes:
    return SIGNING_DOMAIN + hashlib.sha256(canonical_record_bytes(record)).digest()


def sign_record(record: EvidenceRecord, signer: Signer) -> bytes:
    if not isinstance(record, EvidenceRecord):
        raise ProtocolError("record must be an EvidenceRecord")
    if not isinstance(signer, Signer):
        raise ProtocolError("signer must be a Signer")
    if record.key_id != signer.key_id:
        raise ProtocolError("record.key_id does not match signer.key_id")
    return signer.sign(signing_message(record))


def verify_record(record: EvidenceRecord, signature: bytes, verifier: Verifier) -> bool:
    """Fail-closed signature verification; returns False instead of raising on bad input."""
    try:
        if not isinstance(record, EvidenceRecord):
            return False
        if not isinstance(verifier, Verifier):
            return False
        if record.key_id != verifier.key_id:
            return False
        return verifier.verify(signing_message(record), signature)
    except (ProtocolError, TypeError, ValueError, AttributeError):
        return False


def evidence_from_map(data: object) -> EvidenceRecord:
    """Strictly parse a schema v0.2 evidence map; reject missing, extra or mistyped fields."""
    if not isinstance(data, dict):
        raise ProtocolError("evidence record must be a map")
    keys = set(data.keys())
    _require(keys == _RECORD_FIELDS, f"unexpected field set: missing={sorted(_RECORD_FIELDS - keys)} extra={sorted(keys - _RECORD_FIELDS)}")

    health_map = data["health"]
    if not isinstance(health_map, dict):
        raise ProtocolError("health must be a map")
    health_keys = set(health_map.keys())
    _require(health_keys == _HEALTH_FIELDS, f"unexpected health field set: {sorted(health_keys)}")
    for name in ("passed", "policy_id", "report_digest"):
        _require(name in health_map, f"health.{name} missing")
    if not isinstance(health_map["passed"], bool):
        raise ProtocolError("health.passed must be bool")
    _require_nonempty_text(health_map["policy_id"], "health.policy_id")
    _require_bytes(health_map["report_digest"], "health.report_digest", DIGEST_LEN)

    raw_digest = data["raw_digest"]
    if raw_digest is not None:
        _require_bytes(raw_digest, "raw_digest", DIGEST_LEN)
    timestamp = data["timestamp"]
    if timestamp is not None and not (_is_int(timestamp) and timestamp >= 0):
        raise ProtocolError("timestamp must be None or a non-negative int")

    record = EvidenceRecord(
        schema_version=data["schema_version"],  # type: ignore[arg-type]
        evidence_id=_require_bytes(data["evidence_id"], "evidence_id", EVIDENCE_ID_LEN),
        source_id=_require_nonempty_text(data["source_id"], "source_id"),
        acquisition_id=_require_nonempty_text(data["acquisition_id"], "acquisition_id"),
        configuration_id=_require_nonempty_text(data["configuration_id"], "configuration_id"),
        calibration_id=_require_nonempty_text(data["calibration_id"], "calibration_id"),
        controller_id=_require_nonempty_text(data["controller_id"], "controller_id"),
        firmware_digest=_require_bytes(data["firmware_digest"], "firmware_digest", DIGEST_LEN),
        batch_id=_require_nonempty_text(data["batch_id"], "batch_id"),
        job_id=_require_nonempty_text(data["job_id"], "job_id"),
        sample_count=data["sample_count"],  # type: ignore[arg-type]
        payload_digest=_require_bytes(data["payload_digest"], "payload_digest", DIGEST_LEN),
        raw_digest=raw_digest,
        health=HealthSummary(
            passed=health_map["passed"],
            policy_id=health_map["policy_id"],
            report_digest=health_map["report_digest"],
        ),
        counter=data["counter"],  # type: ignore[arg-type]
        timestamp=timestamp,
        policy_version=_require_nonempty_text(data["policy_version"], "policy_version"),
        key_id=data["key_id"],  # type: ignore[arg-type]
    )
    expected_id = _compute_evidence_id(_body_without_id(record))
    _require(record.evidence_id == expected_id, "evidence_id does not match record contents")
    return record


def decode_canonical_record_bytes(data: bytes) -> EvidenceRecord:
    """Parse deterministic CBOR bytes and require that re-encoding is byte-identical."""
    if not isinstance(data, (bytes, bytearray)):
        raise ProtocolError("encoded record must be bytes")
    data = bytes(data)
    try:
        obj = cbor2.loads(data)
    except Exception as exc:  # cbor2 raises its own decode errors
        raise ProtocolError(f"invalid CBOR: {exc}") from exc
    record = evidence_from_map(obj)
    _require(canonical_record_bytes(record) == data, "encoding is not deterministic canonical CBOR")
    return record
