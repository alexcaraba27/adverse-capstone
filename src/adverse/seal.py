"""Sealing: hash every record and sign the hash with Ed25519 (R3).

Anyone with the public key can check a seal. They do not need an Adverse
account or the private key (S3).
"""

import base64
import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

# The fields that make up a sealed record. If any of these change after
# capture, verification fails.
SEALED_FIELDS = (
    "vendor_response_id",
    "candidate_ref",
    "job_id",
    "decision",
    "score",
    "threshold",
    "vendor_explanation",
    "model_version",
    "settings_fingerprint",
    "resume_sha256",
    "captured_at",
)


def sha256_hex(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def canonical_payload(record):
    """The exact bytes that get hashed: sealed fields, sorted, no whitespace."""
    payload = {field: record[field] for field in SEALED_FIELDS}
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def record_hash(record):
    return sha256_hex(canonical_payload(record))


def load_private_key(b64_seed):
    """Load the signing key from a base64-encoded 32-byte seed."""
    return Ed25519PrivateKey.from_private_bytes(base64.b64decode(b64_seed))


def generate_key_seed():
    key = Ed25519PrivateKey.generate()
    raw = key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return base64.b64encode(raw).decode()


def public_key_b64(private_key):
    raw = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return base64.b64encode(raw).decode()


def sign(private_key, hex_hash):
    return base64.b64encode(private_key.sign(hex_hash.encode())).decode()


def verify(record):
    """Return (ok, reason). Checks the hash and the signature.

    Uses only the record itself and the public key stored with it, so a third
    party can run this offline.
    """
    expected_hash = record_hash(record)
    if expected_hash != record["record_hash"]:
        return False, "Record contents do not match the sealed hash"
    try:
        public_key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(record["signer_public_key"])
        )
        public_key.verify(base64.b64decode(record["signature"]), record["record_hash"].encode())
    except (InvalidSignature, ValueError):
        return False, "Signature does not match the sealed hash"
    return True, "Verified"
