"""Đáp án budget và kiểm trình tự tool read-only nhỏ."""


def budget_allows(turns, calls, max_turns, max_calls):
    """Bốn int,counts>=0,limits>0;True khi counts đều còn nhỏ hơn limits. Sai ValueError."""
    if (
        any(type(value) is not int for value in [turns, calls, max_turns, max_calls])
        or min(turns, calls) < 0
        or min(max_turns, max_calls) <= 0
    ):
        raise ValueError("Budget sai.")
    return turns < max_turns and calls < max_calls


def validate_tool_sequence(names):
    """List tên validate_sales/aggregate_sales;aggregate phải có validate trước đó. Lặp read-only và list rỗng được phép. Trả True;sai ValueError;không chứng minh task success."""
    validated = False
    for name in names:
        if name == "validate_sales":
            validated = True
        elif name == "aggregate_sales" and validated:
            pass
        else:
            raise ValueError("Tool ngoài quyền hoặc gọi quá sớm.")
    return True
