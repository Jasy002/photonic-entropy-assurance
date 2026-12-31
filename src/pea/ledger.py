"""Persistent freshness ledger for replay prevention (software prototype).

State (last consumed counter, consumed batch IDs, consumed evidence IDs) is kept
in a single JSON document written atomically (temp file + fsync + os.replace).
An integrity checksum detects accidental corruption and naive edits. This is a
software single-writer ledger: an adversary who can rewrite both the JSON and
its checksum can roll it back. Protected non-volatile storage / anti-rollback
is a hardware (Variant B/C) requirement documented in the threat model.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import threading
from pathlib import Path

LEDGER_VERSION = "pea-ledger/0.1"

_DOC_KEYS = frozenset({"payload", "integrity_sha256"})
_PAYLOAD_KEYS = frozenset({"version", "last_counter", "consumed_batch_ids", "consumed_evidence_ids"})


class LedgerError(Exception):
    """Raised when ledger state is missing, malformed, corrupt or cannot be persisted."""


def _integrity(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _payload(last_counter: int, batch_ids: set[str], evidence_ids: set[str]) -> dict:
    return {
        "version": LEDGER_VERSION,
        "last_counter": last_counter,
        "consumed_batch_ids": sorted(batch_ids),
        "consumed_evidence_ids": sorted(evidence_ids),
    }


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_hex_id(value: object, length: int | None = None) -> bool:
    if not isinstance(value, str) or not value:
        return False
    if length is not None and len(value) != length:
        return False
    return all(ch in "0123456789abcdef" for ch in value)


class FreshnessLedger:
    """File-backed replay ledger with strict validation on every load."""

    def __init__(self, path: str | os.PathLike, *, create_if_missing: bool = True, load_on_init: bool = True):
        self._path = Path(path)
        self._lock = threading.RLock()
        self._last_counter = 0
        self._batch_ids: set[str] = set()
        self._evidence_ids: set[str] = set()
        self._integrity_sha256: str | None = None
        if not self._path.exists():
            if not create_if_missing:
                raise LedgerError("ledger_missing")
            self._write_atomic(_payload(0, set(), set()))
        if load_on_init:
            self.reload()

    @property
    def path(self) -> Path:
        return self._path

    @property
    def last_counter(self) -> int:
        with self._lock:
            return self._last_counter

    @property
    def integrity_checksum(self) -> str:
        """SHA-256 checksum of the loaded/persisted ledger payload (unkeyed)."""
        with self._lock:
            if self._integrity_sha256 is None:
                raise LedgerError("ledger_not_loaded")
            return self._integrity_sha256

    @property
    def consumed_batch_ids(self) -> frozenset[str]:
        with self._lock:
            return frozenset(self._batch_ids)

    @property
    def consumed_evidence_ids(self) -> frozenset[str]:
        with self._lock:
            return frozenset(self._evidence_ids)

    def _write_atomic(self, payload: dict) -> None:
        checksum = _integrity(payload)
        document = {"payload": payload, "integrity_sha256": checksum}
        directory = self._path.parent if str(self._path.parent) else Path(".")
        tmp_name = None
        try:
            directory.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(prefix=self._path.name + ".", suffix=".tmp", dir=str(directory))
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(document, handle, sort_keys=True, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self._path)
            self._integrity_sha256 = checksum
        except OSError as exc:
            if tmp_name is not None:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            raise LedgerError(f"ledger_write_failed: {exc}") from exc

    def reload(self) -> None:
        """Reload and validate the ledger from disk; raise LedgerError on any problem."""
        with self._lock:
            try:
                raw = self._path.read_text(encoding="utf-8")
            except OSError as exc:
                raise LedgerError(f"ledger_unreadable: {exc}") from exc
            try:
                document = json.loads(raw)
            except (ValueError, TypeError) as exc:
                raise LedgerError(f"ledger_malformed_json: {exc}") from exc
            if not isinstance(document, dict) or set(document.keys()) != _DOC_KEYS:
                raise LedgerError("ledger_unexpected_document_structure")
            payload = document["payload"]
            if not isinstance(payload, dict) or set(payload.keys()) != _PAYLOAD_KEYS:
                raise LedgerError("ledger_unexpected_payload_structure")
            if payload["version"] != LEDGER_VERSION:
                raise LedgerError("ledger_unsupported_version")
            last_counter = payload["last_counter"]
            if not _is_int(last_counter) or last_counter < 0:
                raise LedgerError("ledger_invalid_counter")
            batch_ids = payload["consumed_batch_ids"]
            evidence_ids = payload["consumed_evidence_ids"]
            if not isinstance(batch_ids, list) or not all(isinstance(x, str) and x for x in batch_ids):
                raise LedgerError("ledger_invalid_batch_ids")
            if not isinstance(evidence_ids, list) or not all(_is_hex_id(x, 32) for x in evidence_ids):
                raise LedgerError("ledger_invalid_evidence_ids")
            if len(set(batch_ids)) != len(batch_ids) or len(set(evidence_ids)) != len(evidence_ids):
                raise LedgerError("ledger_duplicate_consumed_ids")
            expected = _integrity(payload)
            if not isinstance(document["integrity_sha256"], str) or not hmac.compare_digest(expected, document["integrity_sha256"]):
                raise LedgerError("ledger_integrity_failure")
            # Only commit to in-memory state after full validation.
            self._last_counter = last_counter
            self._batch_ids = set(batch_ids)
            self._evidence_ids = set(evidence_ids)
            self._integrity_sha256 = expected

    def batch_consumed(self, batch_id: str) -> bool:
        with self._lock:
            return batch_id in self._batch_ids

    def evidence_consumed(self, evidence_id_hex: str) -> bool:
        with self._lock:
            return evidence_id_hex in self._evidence_ids

    def is_fresh(self, counter: int, *, batch_id: str, evidence_id_hex: str) -> bool:
        if not _is_int(counter) or counter <= 0:
            return False
        with self._lock:
            return (
                counter > self._last_counter
                and batch_id not in self._batch_ids
                and evidence_id_hex not in self._evidence_ids
            )

    def commit(self, counter: int, *, batch_id: str, evidence_id_hex: str) -> None:
        """Persist consumption of a counter/batch/evidence tuple; fail closed on any error."""
        if not _is_int(counter) or counter <= 0:
            raise LedgerError("ledger_invalid_counter")
        if not isinstance(batch_id, str) or not batch_id:
            raise LedgerError("ledger_invalid_batch_id")
        if not _is_hex_id(evidence_id_hex, 32):
            raise LedgerError("ledger_invalid_evidence_id")
        with self._lock:
            if not self.is_fresh(counter, batch_id=batch_id, evidence_id_hex=evidence_id_hex):
                raise LedgerError("ledger_not_fresh")
            new_batches = set(self._batch_ids) | {batch_id}
            new_evidence = set(self._evidence_ids) | {evidence_id_hex}
            self._write_atomic(_payload(counter, new_batches, new_evidence))
            self._last_counter = counter
            self._batch_ids = new_batches
            self._evidence_ids = new_evidence
