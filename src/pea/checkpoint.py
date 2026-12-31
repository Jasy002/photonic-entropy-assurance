"""Signed audit checkpoints (anchors) for the software prototype.

The audit log is an unkeyed hash chain: a writer with file access can rewrite it,
and tail truncation is invisible to the chain alone. A *checkpoint* is a small
JSON document that records the chain position (record count + head hash) and,
optionally, the freshness-ledger state (last counter + ledger checksum), signed
by a separate Ed25519 checkpoint key (``pea-audit-checkpoint/0.1``).

The gate can be configured with an operator-supplied checkpoint file and the
checkpoint public key. At ``self_check`` / ``recover`` it verifies the signature
and requires the audit chain to extend the anchored position and the ledger to
be at or beyond the anchored state; otherwise the gate faults
(``audit_anchor_failure``). This detects rollback/truncation of the audit log or
ledger *below an anchored checkpoint*.

Limits (documented, not solved here): the checkpoint key is software-only and
must be kept off the service host for the rollback argument to hold; a local
anchor file writable by the same attacker can itself be rolled back; rollback to
exactly the latest anchored state is indistinguishable from that state; and a
checkpoint binds a point in time, not later records. No hardware key custody,
external timestamping or hardware rollback protection is claimed.
"""
from __future__ import annotations

import hmac
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .audit import AUDIT_CHAIN_VERSION, GENESIS_HASH, AuditLogger
from .keys import Signer, Verifier
from .ledger import FreshnessLedger, LedgerError

CHECKPOINT_VERSION = "pea-audit-checkpoint/0.1"
CHECKPOINT_SIGNING_DOMAIN = b"pea-audit-checkpoint-v0.1\x00"

_DOC_KEYS = frozenset({"format", "payload", "key_id", "signature"})
_REQUIRED_PAYLOAD_KEYS = frozenset({"audit_chain_version", "audit_record_count", "audit_head_hash", "created_utc"})
_LEDGER_PAYLOAD_KEYS = frozenset({"ledger_last_counter", "ledger_integrity_sha256"})
_HEX_CHARS = frozenset("0123456789abcdef")
_SIGNATURE_HEX_LEN = 128


class CheckpointError(Exception):
    """Raised when a checkpoint is malformed, badly signed or inconsistent with state."""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(ch in _HEX_CHARS for ch in value)


def canonical_payload_bytes(payload: dict) -> bytes:
    """Deterministic JSON encoding of the checkpoint payload (signed form)."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def sign_checkpoint(
    signer: Signer,
    *,
    audit_record_count: int,
    audit_head_hash: str,
    ledger_last_counter: int | None = None,
    ledger_integrity_sha256: str | None = None,
    created_utc: str | None = None,
) -> dict:
    """Build a signed checkpoint document over an audit position (and optional ledger state)."""
    if not isinstance(signer, Signer):
        raise TypeError("signer must be a Signer")
    if not _is_int(audit_record_count) or audit_record_count < 0:
        raise ValueError("audit_record_count must be a non-negative integer")
    if not _is_hex(audit_head_hash, 64):
        raise ValueError("audit_head_hash must be 64 lowercase hex characters")
    if audit_record_count == 0 and audit_head_hash != GENESIS_HASH:
        raise ValueError("an empty audit chain must anchor the genesis hash")
    if (ledger_last_counter is None) != (ledger_integrity_sha256 is None):
        raise ValueError("ledger_last_counter and ledger_integrity_sha256 must be provided together")
    if ledger_last_counter is not None:
        if not _is_int(ledger_last_counter) or ledger_last_counter < 0:
            raise ValueError("ledger_last_counter must be a non-negative integer")
        if not _is_hex(ledger_integrity_sha256, 64):
            raise ValueError("ledger_integrity_sha256 must be 64 lowercase hex characters")
    if created_utc is None:
        created_utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    if not isinstance(created_utc, str) or not created_utc:
        raise ValueError("created_utc must be a non-empty string")

    payload: dict = {
        "audit_chain_version": AUDIT_CHAIN_VERSION,
        "audit_record_count": audit_record_count,
        "audit_head_hash": audit_head_hash,
        "created_utc": created_utc,
    }
    if ledger_last_counter is not None:
        payload["ledger_last_counter"] = ledger_last_counter
        payload["ledger_integrity_sha256"] = ledger_integrity_sha256
    signature = signer.sign(CHECKPOINT_SIGNING_DOMAIN + canonical_payload_bytes(payload))
    return {
        "format": CHECKPOINT_VERSION,
        "payload": payload,
        "key_id": signer.key_id,
        "signature": signature.hex(),
    }


def verify_checkpoint(document: object, verifier: Verifier) -> dict:
    """Validate the checkpoint structure and signature; return the signed payload."""
    if not isinstance(verifier, Verifier):
        raise TypeError("verifier must be a Verifier")
    if not isinstance(document, dict) or set(document.keys()) != _DOC_KEYS:
        raise CheckpointError("checkpoint_malformed_structure")
    if document.get("format") != CHECKPOINT_VERSION:
        raise CheckpointError("checkpoint_unsupported_format")
    payload = document.get("payload")
    if not isinstance(payload, dict):
        raise CheckpointError("checkpoint_malformed_payload")
    keys = set(payload.keys())
    if not _REQUIRED_PAYLOAD_KEYS.issubset(keys) or not keys <= (_REQUIRED_PAYLOAD_KEYS | _LEDGER_PAYLOAD_KEYS):
        raise CheckpointError("checkpoint_malformed_payload")
    ledger_keys = keys & _LEDGER_PAYLOAD_KEYS
    if ledger_keys and ledger_keys != _LEDGER_PAYLOAD_KEYS:
        raise CheckpointError("checkpoint_malformed_payload")
    if payload.get("audit_chain_version") != AUDIT_CHAIN_VERSION:
        raise CheckpointError("checkpoint_unsupported_audit_chain")
    count = payload.get("audit_record_count")
    head = payload.get("audit_head_hash")
    if not _is_int(count) or count < 0 or not _is_hex(head, 64):
        raise CheckpointError("checkpoint_malformed_payload")
    if count == 0 and head != GENESIS_HASH:
        raise CheckpointError("checkpoint_malformed_payload")
    created = payload.get("created_utc")
    if not isinstance(created, str) or not created:
        raise CheckpointError("checkpoint_malformed_payload")
    if ledger_keys:
        counter = payload.get("ledger_last_counter")
        checksum = payload.get("ledger_integrity_sha256")
        if not _is_int(counter) or counter < 0 or not _is_hex(checksum, 64):
            raise CheckpointError("checkpoint_malformed_payload")

    key_id = document.get("key_id")
    if not isinstance(key_id, str) or not hmac.compare_digest(key_id, verifier.key_id):
        raise CheckpointError("checkpoint_key_id_mismatch")
    signature_hex = document.get("signature")
    if not _is_hex(signature_hex, _SIGNATURE_HEX_LEN):
        raise CheckpointError("checkpoint_malformed_signature")
    message = CHECKPOINT_SIGNING_DOMAIN + canonical_payload_bytes(payload)
    if not verifier.verify(message, bytes.fromhex(signature_hex)):
        raise CheckpointError("checkpoint_signature_invalid")
    return payload


def load_checkpoint(path: str | os.PathLike) -> dict:
    """Read a checkpoint JSON file strictly (duplicate JSON keys rejected)."""
    file_path = Path(path)
    try:
        raw = file_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CheckpointError(f"checkpoint_unreadable: {exc}") from exc
    try:
        document = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except (ValueError, TypeError) as exc:
        raise CheckpointError(f"checkpoint_malformed_json: {exc}") from exc
    if not isinstance(document, dict):
        raise CheckpointError("checkpoint_malformed_structure")
    return document


def _canonical_document(document: dict) -> str:
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def write_checkpoint(path: str | os.PathLike, document: dict) -> None:
    """Atomically write a checkpoint document (temp file + fsync + os.replace).

    The parent directory is not fsync'd; this models process crash safety, not
    guaranteed sudden-power-loss durability.
    """
    if not isinstance(document, dict):
        raise CheckpointError("checkpoint_malformed_structure")
    file_path = Path(path)
    directory = file_path.parent if str(file_path.parent) else Path(".")
    tmp_name = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=file_path.name + ".", suffix=".tmp", dir=str(directory))
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(_canonical_document(document) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, file_path)
    except OSError as exc:
        if tmp_name is not None:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise CheckpointError(f"checkpoint_write_failed: {exc}") from exc


def verify_anchor(
    document: object,
    verifier: Verifier,
    *,
    audit: AuditLogger,
    ledger: FreshnessLedger | None = None,
) -> dict:
    """Verify a checkpoint and check that the audit chain (and ledger) extend it.

    Returns the verified payload; raises CheckpointError (or AuditIntegrityError
    from the audit chain read) when the anchor is invalid or exceeded by a
    rollback.
    """
    if not isinstance(audit, AuditLogger):
        raise TypeError("audit must be an AuditLogger")
    if ledger is not None and not isinstance(ledger, FreshnessLedger):
        raise TypeError("ledger must be a FreshnessLedger or None")
    payload = verify_checkpoint(document, verifier)
    events = audit.read_events()
    anchored_count = payload["audit_record_count"]
    if len(events) < anchored_count:
        raise CheckpointError(
            f"audit_rollback_detected: chain has {len(events)} records, anchor covers {anchored_count}"
        )
    if anchored_count > 0:
        anchored_head = payload["audit_head_hash"]
        actual_head = events[anchored_count - 1]["entry_hash"]
        if not hmac.compare_digest(actual_head, anchored_head):
            raise CheckpointError("audit_anchor_mismatch: anchored record hash differs from the chain")
    if "ledger_last_counter" in payload:
        if ledger is None:
            raise CheckpointError("ledger_required_for_checkpoint")
        anchored_counter = payload["ledger_last_counter"]
        try:
            current_counter = ledger.last_counter
            checksum = ledger.integrity_checksum
        except LedgerError as exc:
            raise CheckpointError(f"ledger_not_loaded: {exc}") from exc
        if current_counter < anchored_counter:
            raise CheckpointError(
                f"ledger_rollback_detected: ledger counter {current_counter} is below anchored counter {anchored_counter}"
            )
        if current_counter == anchored_counter and not hmac.compare_digest(
            checksum, payload["ledger_integrity_sha256"]
        ):
            raise CheckpointError("ledger_anchor_mismatch: ledger checksum differs at the anchored counter")
    return payload


def verify_anchor_file(
    path: str | os.PathLike,
    verifier: Verifier,
    *,
    audit: AuditLogger,
    ledger: FreshnessLedger | None = None,
) -> dict:
    """Load a checkpoint file strictly and check it against current state."""
    return verify_anchor(load_checkpoint(path), verifier, audit=audit, ledger=ledger)
