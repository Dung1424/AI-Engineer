"""Băm và xác minh mật khẩu bằng Argon2id với DUMMY_HASH chống lộ tài khoản qua thời gian."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_HASHER = PasswordHasher()
DUMMY_HASH = _HASHER.hash("may-search-dummy-password-for-constant-time-verification")


def hash_password(password: str) -> str:
    return _HASHER.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _HASHER.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False
