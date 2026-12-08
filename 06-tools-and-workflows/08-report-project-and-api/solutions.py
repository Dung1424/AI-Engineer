"""Đáp án ràng buộc review theo status và hash hiện tại."""

import re


def validate_review(status, current_hash, submitted_hash):
    """Chỉ awaiting_review,hai hash64 hex thường giống nhau trả True;sai ValueError. Đây chưa là auth reviewer."""
    if (
        status != "awaiting_review"
        or any(
            not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)
            for value in [current_hash, submitted_hash]
        )
        or current_hash != submitted_hash
    ):
        raise ValueError("Review không khớp bản nháp.")
    return True
