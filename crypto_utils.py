"""
High-strength cryptographic utilities for Echo Intelligence 360.

Provides:
- HKDF-SHA256 purpose-separated 256-bit key derivation from ECHO_MASTER_KEY or local keyfile
- AES-256-GCM authenticated encryption at rest for text records, API/SMTP secrets, chat history, and uploaded files
- SHA-256 bearer session token hashing
- HMAC-SHA256 constant-time verification for single-use CAPTCHAs and Email OTP codes
"""

import base64
import hashlib
import hmac
import os
import secrets
from functools import lru_cache

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_runtime_data_dir() -> str:
    """Returns a writable data directory, using /tmp/echo_data on read-only serverless hosts like Vercel."""
    override = os.getenv("ECHO_DATA_DIR", "").strip()
    if override:
        target = override
    elif os.getenv("VERCEL"):
        target = os.path.join("/tmp", "echo_data")
    else:
        target = os.path.join(BASE_DIR, "data")
    os.makedirs(target, exist_ok=True)
    return target


DATA_DIR = get_runtime_data_dir()
KEY_FILE = os.getenv("ECHO_KEY_FILE", os.path.join(DATA_DIR, ".echo_master.key"))

TEXT_PREFIX = "enc:v1:"
FILE_MAGIC = b"ECHOENC1"
HKDF_SALT = b"echo-intelligence-360-hkdf-v1"


@lru_cache(maxsize=1)
def _load_master_key() -> bytes:
    """Loads or provisions the 256-bit master key for HKDF derivation."""
    env_secret = os.getenv("ECHO_MASTER_KEY", "").strip()
    if env_secret:
        return hashlib.sha256(env_secret.encode("utf-8")).digest()

    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            raw = f.read()
        if len(raw) == 32:
            return raw
        if raw:
            return hashlib.sha256(raw).digest()

    new_key = secrets.token_bytes(32)
    with open(KEY_FILE, "wb") as f:
        f.write(new_key)
    try:
        os.chmod(KEY_FILE, 0o600)
    except OSError:
        pass
    return new_key


@lru_cache(maxsize=32)
def _derive_subkey(context: str) -> bytes:
    """Derives an isolated 256-bit subkey for a specific storage domain."""
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=HKDF_SALT,
        info=f"echo-360:{context}".encode("utf-8"),
    )
    return hkdf.derive(_load_master_key())


def is_encrypted_text(value: str) -> bool:
    return isinstance(value, str) and value.startswith(TEXT_PREFIX)


def is_encrypted_file(file_path: str) -> bool:
    if not file_path or not os.path.exists(file_path):
        return False
    try:
        with open(file_path, "rb") as f:
            return f.read(len(FILE_MAGIC)) == FILE_MAGIC
    except OSError:
        return False


def encrypt_text(plaintext: str, context: str = "general", aad: str = "") -> str:
    """Encrypts a UTF-8 string using AES-256-GCM with a fresh 96-bit nonce."""
    if not plaintext:
        return plaintext
    if is_encrypted_text(plaintext):
        return plaintext
    key = _derive_subkey(context)
    nonce = secrets.token_bytes(12)
    ct = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), aad.encode("utf-8") if aad else None)
    token = base64.urlsafe_b64encode(nonce + ct).decode("ascii")
    return f"{TEXT_PREFIX}{token}"


def decrypt_text(value: str, context: str = "general", aad: str = "") -> str:
    """Decrypts an AES-256-GCM envelope; passes through legacy unencrypted strings cleanly."""
    if not value or not is_encrypted_text(value):
        return value
    payload = base64.urlsafe_b64decode(value[len(TEXT_PREFIX):].encode("ascii"))
    nonce, ct = payload[:12], payload[12:]
    key = _derive_subkey(context)
    pt = AESGCM(key).decrypt(nonce, ct, aad.encode("utf-8") if aad else None)
    return pt.decode("utf-8")


def encrypt_file_bytes(data: bytes, aad: str = "") -> bytes:
    """Encrypts binary file payloads using AES-256-GCM."""
    if data.startswith(FILE_MAGIC):
        return data
    key = _derive_subkey("uploaded_files")
    nonce = secrets.token_bytes(12)
    ct = AESGCM(key).encrypt(nonce, data, aad.encode("utf-8") if aad else None)
    return FILE_MAGIC + nonce + ct


def decrypt_file_bytes(blob: bytes, aad: str = "") -> bytes:
    """Decrypts binary file payloads; passes through unencrypted legacy files."""
    if not blob.startswith(FILE_MAGIC):
        return blob
    offset = len(FILE_MAGIC)
    nonce = blob[offset : offset + 12]
    ct = blob[offset + 12 :]
    key = _derive_subkey("uploaded_files")
    return AESGCM(key).decrypt(nonce, ct, aad.encode("utf-8") if aad else None)


def encrypt_file_in_place(file_path: str, aad: str = "") -> bool:
    """Rewrites a stored upload in place as AES-256-GCM ciphertext."""
    if not file_path or not os.path.exists(file_path):
        return False
    with open(file_path, "rb") as f:
        raw = f.read()
    if raw.startswith(FILE_MAGIC):
        return True
    encrypted = encrypt_file_bytes(raw, aad=aad)
    with open(file_path, "wb") as f:
        f.write(encrypted)
    return True


def read_decrypted_file_bytes(file_path: str, aad: str = "") -> bytes:
    with open(file_path, "rb") as f:
        blob = f.read()
    return decrypt_file_bytes(blob, aad=aad)


def hash_token(token: str) -> str:
    """Returns hex SHA-256 digest of a bearer session token for DB storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def compute_hmac(context: str, message: str) -> str:
    key = _derive_subkey(f"hmac:{context}")
    return hmac.new(key, message.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_hmac(context: str, message: str, expected_hex: str) -> bool:
    actual = compute_hmac(context, message)
    return hmac.compare_digest(actual, expected_hex)
