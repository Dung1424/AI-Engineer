"""Bài tự làm;đọc docstring và thử số nhỏ trước."""

import math


def retryable(error_name):
    """Chỉ TransientToolError và ToolTimeout trả True;PermanentToolError/ConflictError/NotFoundError/ProviderError trả False;tên khác ValueError."""
    raise NotImplementedError("Tự viết retryable theo docstring.")


def retry_delays(max_attempts, base_delay, cap):
    """attempts int1..10,base hữu hạn>0,cap hữu hạn>=base. Trả max_attempts-1 khoảng min(base*2**index,cap);không jitter/sleep. Sai ValueError."""
    raise NotImplementedError("Tự viết retry_delays theo docstring.")
