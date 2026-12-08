"""Đáp án đối chiếu tiền cùng đơn vị;không tự xác minh nguồn."""

from decimal import Decimal, InvalidOperation


def reconcile(group_totals, total):
    """List chuỗi tiền không âm,không rỗng;cùng đơn vị,total chuỗi tiền hữu hạn không âm. Trả bool tổng nhóm==total;sai dạng/giá trị ValueError."""
    if not group_totals or any(
        not isinstance(value, str) for value in [*group_totals, total]
    ):
        raise ValueError("Cần chuỗi tiền.")
    try:
        values = [Decimal(value) for value in [*group_totals, total]]
    except InvalidOperation as exc:
        raise ValueError("Sai dạng tiền.") from exc
    if any(not value.is_finite() or value < 0 for value in values):
        raise ValueError("Tiền không hữu hạn/âm.")
    return sum(values[:-1], Decimal("0")) == values[-1]
