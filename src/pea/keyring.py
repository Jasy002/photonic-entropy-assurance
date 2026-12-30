"""Verification-key lifecycle registry (software prototype).

The registry holds Ed25519 **public** keys and their lifecycle state:
``active`` (the current signing key), ``retired`` (trusted for verifying
in-flight evidence after a rotation, but no longer active), ``revoked`` (never
trusted again) and ``removed`` (runtime key removal / unavailability). A key
is never stored with private material here.

Lifecycle state can be held in memory or in a small JSON file (atomic
temp+fsync+replace, strict validation, unkeyed SHA-256 integrity checksum) so
that a rotation or revocation survives a gate restart. This is a
software-only registry: an adversary with file-write or host access can edit
the public keys/statuses and recompute the checksum, and runtime changes only
take effect in gate/consumer instances that share this registry object (or
reload the file). Hardware-protected key storage and revocation are Variant
B/C work.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

from .keys import Verifier, key_id_from_public_bytes

KEYRING_VERSION = "pea-keyring/0.1"
STATUS_ACTIVE = "active"
STATUS_RETIRED = "retired"
STATUS_REVOKED = "revoked"
STATUS_REMOVED = "removed"
_STATUSES = frozenset({STATUS_ACTIVE, STATUS_RETIRED, STATUS_REVOKED, STATUS_REMOVED})
_TRUSTED = frozenset({STATUS_ACTIVE, STATUS_RETIRED})
_DOC_KEYS = frozenset({"payload", "integrity_sha256"})
_PAYLOAD_KEYS = frozenset({"version", "keys"})
_ENTRY_KEYS = frozenset({"key_id", "status", "public_key_hex"})
_HEX = frozenset("0123456789abcdef")


class KeyLifecycleError(ValueError):
    """Raised when a key lifecycle operation or keyring load is invalid."""


@dataclass(frozen=True)
class KeyEntry:
    verifier: Verifier
    status: str

    @property
    def key_id(self) -> str:
        return self.verifier.key_id

    @property
    def public_key_hex(self) -> str:
        return self.verifier.public_key_bytes().hex()


def _integrity(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _payload(entries: dict[str, KeyEntry]) -> dict:
    return {
        "version": KEYRING_VERSION,
        "keys": [
            {
                "key_id": key_id,
                "status": entries[key_id].status,
                "public_key_hex": entries[key_id].public_key_hex,
            }
            for key_id in sorted(entries)
        ],
    }


def _is_hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(ch in _HEX for ch in value)


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


class KeyRegistry:
    """Thread-safe Ed25519 verification-key registry with optional file persistence."""

    def __init__(self, path: str | os.PathLike | None = None, *, create_if_missing: bool = True):
        self._path = Path(path) if path is not None else None
        self._lock = threading.RLock()
        self._entries: dict[str, KeyEntry] = {}
        if self._path is not None:
            if self._path.exists():
                self._load_locked()
            elif create_if_missing:
                self._write_atomic(_payload({}))
            else:
                raise KeyLifecycleError("keyring_missing")

    @classmethod
    def from_verifier(cls, verifier: Verifier) -> "KeyRegistry":
        registry = cls()
        registry.register_active(verifier)
        return registry

    # ------------------------------------------------------------- properties

    @property
    def path(self) -> Path | None:
        return self._path

    @property
    def active_key_id(self) -> str | None:
        with self._lock:
            for key_id in sorted(self._entries):
                if self._entries[key_id].status == STATUS_ACTIVE:
                    return key_id
            return None

    @property
    def trusted_key_ids(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(
                key_id
                for key_id in sorted(self._entries)
                if self._entries[key_id].status in _TRUSTED
            )

    @property
    def has_trusted_key(self) -> bool:
        with self._lock:
            return any(entry.status in _TRUSTED for entry in self._entries.values())

    def status(self, key_id: str) -> str | None:
        with self._lock:
            entry = self._entries.get(key_id)
            return entry.status if entry is not None else None

    def snapshot(self) -> tuple[dict[str, str], ...]:
        """Return a sorted, read-only-by-convention snapshot (no private keys)."""
        with self._lock:
            return tuple(
                {
                    "key_id": key_id,
                    "status": self._entries[key_id].status,
                    "public_key_hex": self._entries[key_id].public_key_hex,
                }
                for key_id in sorted(self._entries)
            )

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    # -------------------------------------------------------------- persistence

    def _write_atomic(self, payload: dict) -> None:
        document = {"payload": payload, "integrity_sha256": _integrity(payload)}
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
        except OSError as exc:
            if tmp_name is not None:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            raise KeyLifecycleError(f"keyring_write_failed: {exc}") from exc

    def _load_locked(self) -> None:
        try:
            raw = self._path.read_text(encoding="utf-8")
        except OSError as exc:
            raise KeyLifecycleError(f"keyring_unreadable: {exc}") from exc
        try:
            document = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
        except (ValueError, TypeError) as exc:
            raise KeyLifecycleError(f"keyring_malformed_json: {exc}") from exc
        if not isinstance(document, dict) or set(document.keys()) != _DOC_KEYS:
            raise KeyLifecycleError("keyring_unexpected_document_structure")
        payload = document["payload"]
        if not isinstance(payload, dict) or set(payload.keys()) != _PAYLOAD_KEYS:
            raise KeyLifecycleError("keyring_unexpected_payload_structure")
        if payload["version"] != KEYRING_VERSION:
            raise KeyLifecycleError("keyring_unsupported_version")
        items = payload["keys"]
        if not isinstance(items, list):
            raise KeyLifecycleError("keyring_keys_must_be_a_list")
        entries: dict[str, KeyEntry] = {}
        for item in items:
            if not isinstance(item, dict) or set(item.keys()) != _ENTRY_KEYS:
                raise KeyLifecycleError("keyring_unexpected_entry_structure")
            key_id = item["key_id"]
            status = item["status"]
            public_key_hex = item["public_key_hex"]
            if not _is_hex(key_id, 16):
                raise KeyLifecycleError("keyring_invalid_key_id")
            if status not in _STATUSES:
                raise KeyLifecycleError("keyring_invalid_status")
            if not _is_hex(public_key_hex, 64):
                raise KeyLifecycleError("keyring_invalid_public_key_hex")
            try:
                verifier = Verifier.from_public_bytes(bytes.fromhex(public_key_hex))
            except ValueError as exc:
                raise KeyLifecycleError(f"keyring_invalid_public_key: {exc}") from exc
            if key_id_from_public_bytes(verifier.public_key_bytes()) != key_id:
                raise KeyLifecycleError("keyring_key_id_does_not_match_public_key")
            if key_id in entries:
                raise KeyLifecycleError("keyring_duplicate_key_id")
            entries[key_id] = KeyEntry(verifier, status)
        active = [key_id for key_id, entry in entries.items() if entry.status == STATUS_ACTIVE]
        if len(active) > 1:
            raise KeyLifecycleError("keyring_multiple_active_keys")
        expected = _integrity(payload)
        if not isinstance(document["integrity_sha256"], str) or not hmac.compare_digest(
            expected, document["integrity_sha256"]
        ):
            raise KeyLifecycleError("keyring_integrity_failure")
        # Commit to memory only after complete validation.
        self._entries = entries

    def _commit_locked(self, new_entries: dict[str, KeyEntry]) -> None:
        if self._path is not None:
            self._write_atomic(_payload(new_entries))
        self._entries = new_entries

    def reload(self) -> None:
        """Re-read the backing file and replace memory only after full validation.

        Path-less (in-memory) registries ignore this. On a missing, unreadable or
        invalid file ``KeyLifecycleError`` is raised and the previous in-memory
        state is left unchanged.
        """
        if self._path is None:
            return
        with self._lock:
            if not self._path.exists():
                raise KeyLifecycleError("keyring_missing")
            self._load_locked()

    # ---------------------------------------------------------------- mutations

    def register_active(self, verifier: Verifier) -> KeyEntry:
        """Register the initial active key; fail if a key is already active or known."""
        if not isinstance(verifier, Verifier):
            raise TypeError("verifier must be a Verifier")
        with self._lock:
            if verifier.key_id in self._entries:
                raise KeyLifecycleError("key_already_known")
            if self.active_key_id is not None:
                raise KeyLifecycleError("active_key_already_exists")
            entry = KeyEntry(verifier, STATUS_ACTIVE)
            new_entries = dict(self._entries)
            new_entries[verifier.key_id] = entry
            self._commit_locked(new_entries)
            return entry

    def register_retired(self, verifier: Verifier) -> KeyEntry:
        """Register an additional key trusted only for verification (not active)."""
        if not isinstance(verifier, Verifier):
            raise TypeError("verifier must be a Verifier")
        with self._lock:
            if verifier.key_id in self._entries:
                raise KeyLifecycleError("key_already_known")
            entry = KeyEntry(verifier, STATUS_RETIRED)
            new_entries = dict(self._entries)
            new_entries[verifier.key_id] = entry
            self._commit_locked(new_entries)
            return entry

    def rotate(self, new_verifier: Verifier) -> str | None:
        """Make ``new_verifier`` active and retire any current active key.

        Returns the previously active key id (or ``None``). The new key must not
        already be known; a revoked/removed key id cannot be re-admitted.
        """
        if not isinstance(new_verifier, Verifier):
            raise TypeError("verifier must be a Verifier")
        with self._lock:
            if new_verifier.key_id in self._entries:
                raise KeyLifecycleError("key_already_known")
            previous_active = self.active_key_id
            new_entries: dict[str, KeyEntry] = {}
            for key_id, entry in self._entries.items():
                if entry.status == STATUS_ACTIVE:
                    new_entries[key_id] = KeyEntry(entry.verifier, STATUS_RETIRED)
                else:
                    new_entries[key_id] = entry
            new_entries[new_verifier.key_id] = KeyEntry(new_verifier, STATUS_ACTIVE)
            self._commit_locked(new_entries)
            return previous_active

    def revoke(self, key_id: str) -> None:
        """Revoke a known trusted key; revocation is terminal and idempotent."""
        if not isinstance(key_id, str) or not key_id:
            raise ValueError("key_id must be a non-empty string")
        with self._lock:
            entry = self._entries.get(key_id)
            if entry is None:
                raise KeyLifecycleError("unknown_key_id")
            if entry.status == STATUS_REVOKED:
                return
            if entry.status == STATUS_REMOVED:
                raise KeyLifecycleError("key_already_removed")
            new_entries = dict(self._entries)
            new_entries[key_id] = KeyEntry(entry.verifier, STATUS_REVOKED)
            self._commit_locked(new_entries)

    def remove(self, key_id: str) -> None:
        """Mark a trusted key unavailable at runtime; removal is terminal and idempotent."""
        if not isinstance(key_id, str) or not key_id:
            raise ValueError("key_id must be a non-empty string")
        with self._lock:
            entry = self._entries.get(key_id)
            if entry is None:
                raise KeyLifecycleError("unknown_key_id")
            if entry.status == STATUS_REMOVED:
                return
            if entry.status == STATUS_REVOKED:
                raise KeyLifecycleError("key_already_revoked")
            new_entries = dict(self._entries)
            new_entries[key_id] = KeyEntry(entry.verifier, STATUS_REMOVED)
            self._commit_locked(new_entries)

    # -------------------------------------------------------------- verification

    def authenticate(self, key_id: object, message: bytes, signature: bytes) -> tuple[bool, str | None]:
        """Verify ``message``/``signature`` under a trusted key.

        Returns ``(True, None)`` on success. Failure reason codes:
        ``key_revoked`` (explicitly revoked), ``key_unavailable`` (runtime
        removed) or ``invalid_evidence_authentication`` (unknown key id or bad
        signature). Never raises on malformed input.
        """
        with self._lock:
            entry = self._entries.get(key_id) if isinstance(key_id, str) else None
        if entry is None:
            return False, "invalid_evidence_authentication"
        if entry.status == STATUS_REVOKED:
            return False, "key_revoked"
        if entry.status == STATUS_REMOVED:
            return False, "key_unavailable"
        if entry.status not in _TRUSTED:
            return False, "invalid_evidence_authentication"
        if not entry.verifier.verify(message, signature):
            return False, "invalid_evidence_authentication"
        return True, None
