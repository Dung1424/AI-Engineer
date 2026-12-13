"""Argon2id; không ghi mật khẩu thô hoặc hash vào log/API."""

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

HASHER = PasswordHasher()
DUMMY_HASH = HASHER.hash("dummy-password-never-used-for-an-account")


def hash_password(password):
    return HASHER.hash(password)


def verify_password(encoded, password):
    try:
        return HASHER.verify(encoded, password)
    except VerificationError:
        return False
