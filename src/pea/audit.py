"""Hash-chained append-only JSONL audit logger for release decisions.

The audit log records decision metadata (IDs, reason codes, counters, policy
versions, key-lifecycle events) and never secret key material, signatures or
raw payload bytes.

Tamper-evidence (software only): each record carries a contiguous ``seq``, the
previous record's ``entry_hash`` and its own domain-separated SHA-256
``entry_hash`` over the canonical JSON of the remaining fields. Editing,
inserting or deleting a line breaks the chain and is detected on the next
load/verify. The chain is **unkeyed**: a host or file writer who can rewrite the
whole file can recompute the hashes, and truncation of the tail is only
detectable if the head hash is anchored externally. The audit log is not
fsync'd per append, is single-writer, and is not authoritative for freshness.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

AUDIT_CHAIN_VERSION = "pea-audit-chain/0.1"
AUDIT_HASH_DOMAIN = b"pea-audit-chain-v0.1\x00"
GENESIS_HASH = "0" * 64
_RESERVED_FIELDS = frozenset({"event", "utc_time", "seq", "prev_hash", "entry_hash"})


class AuditError(Exception):
    """Raised when an audit record cannot be read, verified or written."""


class AuditIntegrityError(AuditError):
    """Raised when the audit hash chain fails validation."""


def _canonical_json(record: dict) -> str:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)


def _entry_hash(record_without_hash: dict) -> str:
    body = _canonical_json(record_without_hash).encode("utf-8")
    return hashlib.sha256(AUDIT_HASH_DOMAIN + body).hexdigest()


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _read_and_verify(path: Path) -> list[dict]:
    """Read the whole JSONL file and verify the hash chain; return records."""
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise AuditError(f"audit_read_failed: {exc}") from exc
    if raw == "":
        return []
    if not raw.endswith("\n"):
        raise AuditIntegrityError("audit_missing_trailing_newline")
    lines = raw.splitlines()
    events: list[dict] = []
    previous = GENESIS_HASH
    for index, line in enumerate(lines, start=1):
        if line.strip() == "":
            raise AuditIntegrityError(f"audit_blank_line_at_record_{index}")
        try:
            record = json.loads(line, object_pairs_hook=_reject_duplicate_keys)
        except (ValueError, TypeError) as exc:
            raise AuditIntegrityError(f"audit_malformed_json_at_record_{index}: {exc}") from exc
        if not isinstance(record, dict):
            raise AuditIntegrityError(f"audit_record_not_object_at_{index}")
        missing = _RESERVED_FIELDS - set(record)
        if missing:
            raise AuditIntegrityError(f"audit_missing_fields_at_record_{index}: {sorted(missing)}")
        if not isinstance(record["event"], str) or not record["event"]:
            raise AuditIntegrityError(f"audit_invalid_event_at_record_{index}")
        if not isinstance(record["utc_time"], str) or not record["utc_time"]:
            raise AuditIntegrityError(f"audit_invalid_time_at_record_{index}")
        seq = record["seq"]
        if not isinstance(seq, int) or isinstance(seq, bool) or seq != index:
            raise AuditIntegrityError(f"audit_sequence_mismatch_at_record_{index}")
        prev_hash = record["prev_hash"]
        if not isinstance(prev_hash, str) or not hmac.compare_digest(prev_hash, previous):
            raise AuditIntegrityError(f"audit_previous_hash_mismatch_at_record_{index}")
        entry_hash = record["entry_hash"]
        if not isinstance(entry_hash, str) or len(entry_hash) != 64:
            raise AuditIntegrityError(f"audit_invalid_entry_hash_at_record_{index}")
        body = {key: value for key, value in record.items() if key != "entry_hash"}
        expected = _entry_hash(body)
        if not hmac.compare_digest(expected, entry_hash):
            raise AuditIntegrityError(f"audit_entry_hash_mismatch_at_record_{index}")
        events.append(record)
        previous = entry_hash
    return events


class AuditLogger:
    def __init__(self, path: str | Path | None = None):
        self._path = Path(path) if path is not None else None
        self._lock = threading.RLock()

    @property
    def path(self) -> Path | None:
        return self._path

    def log(self, event: str, **fields) -> None:
        if not isinstance(event, str) or not event:
            raise AuditError("audit_event_must_be_nonempty_text")
        reserved = _RESERVED_FIELDS.intersection(fields)
        if reserved:
            raise AuditError(f"audit_reserved_fields: {sorted(reserved)}")
        if self._path is None:
            return
        record = {
            "event": event,
            "utc_time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        }
        record.update(fields)
        with self._lock:
            # Re-read on every append: detects out-of-band tampering before
            # extending the chain and picks up the true head (single-writer).
            events = _read_and_verify(self._path)
            record["seq"] = len(events) + 1
            record["prev_hash"] = events[-1]["entry_hash"] if events else GENESIS_HASH
            record["entry_hash"] = _entry_hash(record)
            line = _canonical_json(record)
            try:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with open(self._path, "a", encoding="utf-8", newline="\n") as handle:
                    handle.write(line + "\n")
                    handle.flush()
            except OSError as exc:
                raise AuditError(f"audit_write_failed: {exc}") from exc

    def verify(self) -> tuple[int, str]:
        """Verify the chain; return (record_count, head_hash). Raises AuditIntegrityError."""
        if self._path is None:
            return 0, GENESIS_HASH
        with self._lock:
            events = _read_and_verify(self._path)
            return len(events), (events[-1]["entry_hash"] if events else GENESIS_HASH)

    def read_events(self) -> list[dict]:
        """Return verified audit records in order; raise on a broken chain."""
        if self._path is None:
            return []
        with self._lock:
            return _read_and_verify(self._path)
