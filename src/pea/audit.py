"""Append-only JSONL audit logger for release decisions.

The audit log records decision metadata (IDs, reason codes, counters, policy
versions) and never secret key material or raw payload bytes.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path


class AuditError(Exception):
    """Raised when an audit record cannot be written."""


class AuditLogger:
    def __init__(self, path: str | Path | None = None):
        self._path = Path(path) if path is not None else None
        self._lock = threading.Lock()

    @property
    def path(self) -> Path | None:
        return self._path

    def log(self, event: str, **fields) -> None:
        if self._path is None:
            return
        record = {
            "event": event,
            "utc_time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        }
        record.update(fields)
        line = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
        try:
            with self._lock:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with open(self._path, "a", encoding="utf-8", newline="\n") as handle:
                    handle.write(line + "\n")
                    handle.flush()
        except OSError as exc:
            raise AuditError(f"audit_write_failed: {exc}") from exc

    def read_events(self) -> list[dict]:
        if self._path is None or not self._path.exists():
            return []
        events = []
        with open(self._path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    events.append(json.loads(line))
        return events
