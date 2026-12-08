"""Đáp án fingerprint input và version check."""

import hashlib, json, re


def request_fingerprint(dataset_id, snapshot_sha256, workflow_version):
    """dataset_id str không rỗng,hash64 hex thường,version int>0;SHA256 JSON sort_keys=True của đúng3 khóa dataset_id,snapshot_sha256,workflow_version. Sai ValueError."""
    if (
        not isinstance(dataset_id, str)
        or not dataset_id
        or not isinstance(snapshot_sha256, str)
        or not re.fullmatch(r"[0-9a-f]{64}", snapshot_sha256)
        or type(workflow_version) is not int
        or workflow_version <= 0
    ):
        raise ValueError("Fingerprint input sai.")
    payload = {
        "dataset_id": dataset_id,
        "snapshot_sha256": snapshot_sha256,
        "workflow_version": workflow_version,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def check_expected_version(actual, expected):
    """Hai int không âm bằng nhau trả True,khác/sai kiểu báo ValueError;không tự tăng version."""
    if (
        type(actual) is not int
        or type(expected) is not int
        or min(actual, expected) < 0
        or actual != expected
    ):
        raise ValueError("Version không khớp.")
    return True
