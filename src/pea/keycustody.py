"""Demonstration key-custody helpers for lab-run/operator tooling.

Keys are still software-only: they live in process memory after loading. These
helpers only avoid hard-coded keys in scripts by reading an Ed25519 key from a
process-environment secret or a PEM file; they do not provide hardware key
custody, attestation or protection against a compromised host.

On POSIX, ``load_signer_from_file`` refuses private-key files readable/writable
by group or others (mode must be 0600/0400-style). On Windows the stdlib cannot
reliably inspect file ACLs, so that permission check is skipped and operators
must rely on OS ACLs or the environment-secret loader. Error messages never
include key material or passwords.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path

from .keys import KeyFormatError, Signer, Verifier


class KeyCustodyError(Exception):
    """Raised when an operator key cannot be loaded safely."""


def _password_bytes(password: str | bytes | bytearray | None) -> bytes | None:
    if password is None:
        return None
    if isinstance(password, str):
        return password.encode("utf-8") if password else None
    if isinstance(password, (bytes, bytearray)):
        return bytes(password) if password else None
    raise TypeError("password must be str, bytes or None")


def load_signer_from_env(
    *,
    key_env: str = "PEA_SIGNING_KEY_PEM",
    password_env: str | None = None,
) -> Signer:
    """Load an Ed25519 signing key (PEM) from an environment variable.

    ``password_env`` optionally names an environment variable holding the
    password for an encrypted PKCS#8 PEM.
    """
    if not isinstance(key_env, str) or not key_env:
        raise ValueError("key_env must be a non-empty string")
    if password_env is not None and (not isinstance(password_env, str) or not password_env):
        raise ValueError("password_env must be a non-empty string or None")
    pem = os.environ.get(key_env)
    if not pem or not pem.strip():
        raise KeyCustodyError(f"key_env_missing: {key_env}")
    password = os.environ.get(password_env) if password_env else None
    try:
        return Signer.from_pem(pem.encode("utf-8"), password=_password_bytes(password))
    except (KeyFormatError, ValueError, TypeError):
        raise KeyCustodyError("key_invalid_or_wrong_password") from None


def load_signer_from_file(
    path: str | os.PathLike,
    *,
    password: str | bytes | bytearray | None = None,
    enforce_permissions: bool = True,
) -> Signer:
    """Load an Ed25519 signing key (PEM) from a file.

    On POSIX with ``enforce_permissions`` the file must not be accessible by
    group/others (for example mode 0600 or 0400). On Windows this mode check is
    skipped because the stdlib does not expose ACLs; see the module docstring.
    """
    if not isinstance(path, (str, os.PathLike)):
        raise TypeError("path must be a path")
    file_path = Path(path)
    if enforce_permissions and os.name == "posix":
        try:
            mode = stat.S_IMODE(file_path.stat().st_mode)
        except OSError as exc:
            raise KeyCustodyError(f"key_file_unreadable: {exc}") from exc
        if mode & 0o077:
            raise KeyCustodyError(f"key_file_permissions_too_open: mode {oct(mode)}; require 0600/0400")
    password_bytes = _password_bytes(password)
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        raise KeyCustodyError(f"key_file_unreadable: {exc}") from exc
    try:
        return Signer.from_pem(raw, password=password_bytes)
    except (KeyFormatError, ValueError, TypeError):
        raise KeyCustodyError("key_invalid_or_wrong_password") from None


def load_verifier_from_env(*, key_env: str = "PEA_CHECKPOINT_PUBLIC_KEY_PEM") -> Verifier:
    """Load an Ed25519 public key (PEM) from an environment variable."""
    if not isinstance(key_env, str) or not key_env:
        raise ValueError("key_env must be a non-empty string")
    pem = os.environ.get(key_env)
    if not pem or not pem.strip():
        raise KeyCustodyError(f"key_env_missing: {key_env}")
    try:
        return Verifier.from_pem(pem.encode("utf-8"))
    except (KeyFormatError, ValueError, TypeError):
        raise KeyCustodyError("public_key_invalid") from None


def load_verifier_from_file(path: str | os.PathLike) -> Verifier:
    """Load an Ed25519 public key (PEM) from a file."""
    if not isinstance(path, (str, os.PathLike)):
        raise TypeError("path must be a path")
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise KeyCustodyError(f"key_file_unreadable: {exc}") from exc
    try:
        return Verifier.from_pem(raw)
    except (KeyFormatError, ValueError, TypeError):
        raise KeyCustodyError("public_key_invalid") from None
