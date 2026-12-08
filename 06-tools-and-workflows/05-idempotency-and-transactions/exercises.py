"""Bài tự làm;đọc docstring và thử số nhỏ trước."""

import hashlib, json, re


def request_fingerprint(dataset_id, snapshot_sha256, workflow_version):
    """dataset_id str không rỗng,hash64 hex thường,version int>0;SHA256 JSON sort_keys=True của đúng3 khóa dataset_id,snapshot_sha256,workflow_version. Sai ValueError."""
    raise NotImplementedError("Tự viết request_fingerprint theo docstring.")


def check_expected_version(actual, expected):
    """Hai int không âm bằng nhau trả True,khác/sai kiểu báo ValueError;không tự tăng version."""
    raise NotImplementedError("Tự viết check_expected_version theo docstring.")
