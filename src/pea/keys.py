"""Ed25519 key helpers for evidence protocol v0.3.

Uses the OpenSSL-backed ``cryptography`` library; no custom cryptographic
primitives are implemented here. Software key custody is for research and
testing only — production key management is out of scope (see threat model).

Key identifier: first 16 hex characters of SHA-256("pea-key-id-v0.3\\x00" || raw 32-byte public key).
"""
from __future__ import annotations

import hashlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

KEY_ID_DOMAIN = b"pea-key-id-v0.3\x00"
ED25519_KEY_LEN = 32
ED25519_SIGNATURE_LEN = 64


class KeyFormatError(ValueError):
    """Raised for malformed key material."""


def key_id_from_public_bytes(raw_public_key: bytes) -> str:
    if not isinstance(raw_public_key, (bytes, bytearray)) or len(raw_public_key) != ED25519_KEY_LEN:
        raise KeyFormatError("Ed25519 public key must be 32 raw bytes")
    digest = hashlib.sha256(KEY_ID_DOMAIN + bytes(raw_public_key)).digest()
    return digest.hex()[:16]


class Verifier:
    """Holds an Ed25519 public key and verifies signatures fail-closed."""

    __slots__ = ("_public_key", "_raw", "key_id")

    def __init__(self, public_key: Ed25519PublicKey):
        if not isinstance(public_key, Ed25519PublicKey):
            raise KeyFormatError("expected an Ed25519 public key")
        raw = public_key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        self._public_key = public_key
        self._raw = raw
        self.key_id = key_id_from_public_bytes(raw)

    @classmethod
    def from_public_bytes(cls, raw: bytes) -> "Verifier":
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != ED25519_KEY_LEN:
            raise KeyFormatError("Ed25519 public key must be 32 raw bytes")
        try:
            return cls(Ed25519PublicKey.from_public_bytes(bytes(raw)))
        except ValueError as exc:
            raise KeyFormatError(f"invalid Ed25519 public key: {exc}") from exc

    @classmethod
    def from_pem(cls, data: bytes) -> "Verifier":
        if not isinstance(data, (bytes, bytearray)):
            raise KeyFormatError("PEM data must be bytes")
        try:
            key = serialization.load_pem_public_key(bytes(data))
        except ValueError as exc:
            raise KeyFormatError(f"invalid public-key PEM: {exc}") from exc
        if not isinstance(key, Ed25519PublicKey):
            raise KeyFormatError("PEM does not contain an Ed25519 public key")
        return cls(key)

    def public_key_bytes(self) -> bytes:
        return self._raw

    def to_pem(self) -> bytes:
        return self._public_key.public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )

    def verify(self, message: bytes, signature: bytes) -> bool:
        """Return True only for a valid 64-byte Ed25519 signature; never raise on bad input."""
        if not isinstance(message, (bytes, bytearray)):
            return False
        if not isinstance(signature, (bytes, bytearray)) or len(signature) != ED25519_SIGNATURE_LEN:
            return False
        try:
            self._public_key.verify(bytes(signature), bytes(message))
            return True
        except (InvalidSignature, ValueError, TypeError):
            return False

    def __repr__(self) -> str:
        return f"Verifier(key_id={self.key_id!r})"


class Signer:
    """Holds an Ed25519 private key for signing evidence records."""

    __slots__ = ("_private_key", "_verifier")

    def __init__(self, private_key: Ed25519PrivateKey):
        if not isinstance(private_key, Ed25519PrivateKey):
            raise KeyFormatError("expected an Ed25519 private key")
        self._private_key = private_key
        self._verifier = Verifier(private_key.public_key())

    @classmethod
    def generate(cls) -> "Signer":
        return cls(Ed25519PrivateKey.generate())

    @classmethod
    def from_private_bytes(cls, raw: bytes) -> "Signer":
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != ED25519_KEY_LEN:
            raise KeyFormatError("Ed25519 private key must be 32 raw bytes")
        try:
            return cls(Ed25519PrivateKey.from_private_bytes(bytes(raw)))
        except ValueError as exc:
            raise KeyFormatError(f"invalid Ed25519 private key: {exc}") from exc

    @classmethod
    def from_pem(cls, data: bytes, password: bytes | None = None) -> "Signer":
        if not isinstance(data, (bytes, bytearray)):
            raise KeyFormatError("PEM data must be bytes")
        try:
            key = serialization.load_pem_private_key(bytes(data), password=password)
        except (ValueError, TypeError) as exc:
            raise KeyFormatError(f"invalid private-key PEM: {exc}") from exc
        if not isinstance(key, Ed25519PrivateKey):
            raise KeyFormatError("PEM does not contain an Ed25519 private key")
        return cls(key)

    @property
    def key_id(self) -> str:
        return self._verifier.key_id

    def verifier(self) -> Verifier:
        return self._verifier

    def private_bytes(self) -> bytes:
        """Return the raw 32-byte private key. Callers must protect it (tests/fixtures only)."""
        return self._private_key.private_bytes(
            serialization.Encoding.Raw,
            serialization.PrivateFormat.Raw,
            serialization.NoEncryption(),
        )

    def to_pem(self, password: bytes | None = None) -> bytes:
        encryption = (
            serialization.BestAvailableEncryption(bytes(password))
            if password
            else serialization.NoEncryption()
        )
        return self._private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            encryption,
        )

    def sign(self, message: bytes) -> bytes:
        if not isinstance(message, (bytes, bytearray)):
            raise TypeError("message must be bytes")
        return self._private_key.sign(bytes(message))

    def __repr__(self) -> str:
        return f"Signer(key_id={self.key_id!r})"
