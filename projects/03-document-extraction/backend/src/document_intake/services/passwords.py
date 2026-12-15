"""Băm và xác minh mật khẩu bằng Argon2id kèm DUMMY_HASH chống timing attack."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

HASHER = PasswordHasher()
DUMMY_HASH = HASHER.hash("may-documents-dummy-password-timing-defense")


def hash_password(password: str) -> str:
    return HASHER.hash(password)


def verify_password(encoded: str, password: str) -> bool:
    try:
        return HASHER.verify(encoded, password)
    except VerifyMismatchError:
        return False
