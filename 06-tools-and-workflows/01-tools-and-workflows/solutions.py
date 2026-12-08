"""Đáp án tham khảo tiền thập phân;thử tự tính trước."""

from decimal import Decimal
import re


def line_total(quantity, unit_price):
    """quantity int>0,unit_price str chữ số không âm đúng2 số lẻ;trả chuỗi tiền2 số lẻ. Sai ValueError."""
    if (
        type(quantity) is not int
        or quantity <= 0
        or not isinstance(unit_price, str)
        or not re.fullmatch(r"[0-9]+\.[0-9]{2}", unit_price)
    ):
        raise ValueError("Đầu vào số lượng/giá không hợp lệ.")
    return format(Decimal(unit_price) * quantity, ".2f")
