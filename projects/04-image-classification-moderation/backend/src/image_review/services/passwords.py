"""Băm mật khẩu bằng Argon2id và bảo vệ thời gian phản hồi bằng DUMMY_HASH."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_HASHER = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=1)
DUMMY_HASH = _HASHER.hash("may-lens-dummy-password-for-constant-timing")


def hash_password(password: str) -> str:
    return _HASHER.hash(password)


def verify_password(encoded_hash: str, password: str) -> bool:
    try:
        return _HASHER.verify(encoded_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
