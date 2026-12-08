"""Đáp án phân loại retry và backoff minh họa,không sleep."""

import math


def retryable(error_name):
    """Chỉ TransientToolError và ToolTimeout trả True;PermanentToolError/ConflictError/NotFoundError/ProviderError trả False;tên khác ValueError."""
    if error_name in {"TransientToolError", "ToolTimeout"}:
        return True
    if error_name in {
        "PermanentToolError",
        "ConflictError",
        "NotFoundError",
        "ProviderError",
    }:
        return False
    raise ValueError("Tên lỗi chưa có chính sách.")


def retry_delays(max_attempts, base_delay, cap):
    """attempts int1..10,base hữu hạn>0,cap hữu hạn>=base. Trả max_attempts-1 khoảng min(base*2**index,cap);không jitter/sleep. Sai ValueError."""
    if (
        type(max_attempts) is not int
        or not 1 <= max_attempts <= 10
        or not math.isfinite(base_delay)
        or not math.isfinite(cap)
        or base_delay <= 0
        or cap < base_delay
    ):
        raise ValueError("Budget/backoff sai.")
    return [min(base_delay * 2**index, cap) for index in range(max_attempts - 1)]
