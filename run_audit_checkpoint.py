"""Operator tool: create and verify signed audit/ledger checkpoint anchors.

Software-only operator utility for the local prototype. It reads the audit
hash chain and freshness ledger, signs a checkpoint (``pea-audit-checkpoint/0.1``)
with a checkpoint key taken from an environment secret or PEM file, and checks
an existing checkpoint against the current chain and ledger state.

Examples (from the repository root):
    python run_audit_checkpoint.py create --audit audit.jsonl --ledger ledger.json \\
        --out checkpoint.json --signing-key-env PEA_CHECKPOINT_KEY_PEM
    python run_audit_checkpoint.py verify --audit audit.jsonl --ledger ledger.json \\
        --checkpoint checkpoint.json --public-key-env PEA_CHECKPOINT_PUBLIC_KEY_PEM

The checkpoint private key should be kept off the service host when the anchor
is meant to detect rollback by someone with file access on that host. This tool
does not provide hardware key custody or external timestamping; see
``docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`` for the limits.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from pea.audit import GENESIS_HASH, AuditError, AuditLogger
from pea.checkpoint import CheckpointError, sign_checkpoint, verify_anchor_file, write_checkpoint
from pea.keycustody import (
    KeyCustodyError,
    load_signer_from_env,
    load_signer_from_file,
    load_verifier_from_env,
    load_verifier_from_file,
)
from pea.ledger import FreshnessLedger, LedgerError

DEFAULT_SIGNING_KEY_ENV = "PEA_CHECKPOINT_KEY_PEM"
DEFAULT_PUBLIC_KEY_ENV = "PEA_CHECKPOINT_PUBLIC_KEY_PEM"
DEFAULT_PASSWORD_ENV = "PEA_CHECKPOINT_KEY_PASSWORD"


def _load_signer(args: argparse.Namespace):
    if args.signing_key_file:
        password = os.environ.get(args.password_env) if args.password_env else None
        return load_signer_from_file(args.signing_key_file, password=password)
    return load_signer_from_env(key_env=args.signing_key_env, password_env=args.password_env)


def _load_verifier(args: argparse.Namespace):
    if args.public_key_file:
        return load_verifier_from_file(args.public_key_file)
    return load_verifier_from_env(key_env=args.public_key_env or DEFAULT_PUBLIC_KEY_ENV)


def _cmd_create(args: argparse.Namespace) -> int:
    audit = AuditLogger(args.audit)
    events = audit.read_events()
    count = len(events)
    head = events[-1]["entry_hash"] if events else GENESIS_HASH
    ledger = FreshnessLedger(args.ledger, create_if_missing=False)
    signer = _load_signer(args)
    document = sign_checkpoint(
        signer,
        audit_record_count=count,
        audit_head_hash=head,
        ledger_last_counter=ledger.last_counter,
        ledger_integrity_sha256=ledger.integrity_checksum,
    )
    write_checkpoint(args.out, document)
    summary = {
        "checkpoint": str(args.out),
        "format": document["format"],
        "audit_record_count": count,
        "audit_head_hash": head,
        "ledger_last_counter": ledger.last_counter,
        "key_id": signer.key_id,
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    audit = AuditLogger(args.audit)
    ledger = FreshnessLedger(args.ledger, create_if_missing=False) if args.ledger else None
    verifier = _load_verifier(args)
    payload = verify_anchor_file(args.checkpoint, verifier, audit=audit, ledger=ledger)
    summary = {
        "verified": True,
        "checkpoint": str(args.checkpoint),
        "audit_record_count": payload["audit_record_count"],
        "audit_head_hash": payload["audit_head_hash"],
        "ledger_last_counter": payload.get("ledger_last_counter"),
        "key_id": verifier.key_id,
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create or verify a signed audit/ledger checkpoint (software prototype, synthetic/test keys only)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create", help="sign a checkpoint over the current audit chain and ledger state")
    create.add_argument("--audit", required=True, help="path to the hash-chained audit JSONL file")
    create.add_argument("--ledger", required=True, help="path to the freshness ledger JSON file (must exist)")
    create.add_argument("--out", required=True, help="output path for the signed checkpoint JSON")
    create.add_argument("--signing-key-file", help="PEM file with the checkpoint Ed25519 private key")
    create.add_argument(
        "--signing-key-env",
        default=DEFAULT_SIGNING_KEY_ENV,
        help=f"environment variable holding the checkpoint private-key PEM (default: {DEFAULT_SIGNING_KEY_ENV})",
    )
    create.add_argument(
        "--password-env",
        default=None,
        help=f"optional environment variable holding the private-key password (e.g. {DEFAULT_PASSWORD_ENV})",
    )
    create.set_defaults(handler=_cmd_create)

    verify = sub.add_parser("verify", help="verify a checkpoint against the current audit chain and ledger")
    verify.add_argument("--checkpoint", required=True, help="path to the signed checkpoint JSON")
    verify.add_argument("--audit", required=True, help="path to the audit JSONL file")
    verify.add_argument("--ledger", help="path to the ledger JSON file (required if the checkpoint binds ledger state)")
    verify.add_argument("--public-key-file", help="PEM file with the checkpoint Ed25519 public key")
    verify.add_argument(
        "--public-key-env",
        default=None,
        help=f"environment variable holding the checkpoint public-key PEM (default: {DEFAULT_PUBLIC_KEY_ENV})",
    )
    verify.set_defaults(handler=_cmd_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (CheckpointError, AuditError, LedgerError, KeyCustodyError, OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
