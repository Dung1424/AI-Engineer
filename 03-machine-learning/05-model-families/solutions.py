"""Đáp án hai phép tính nhỏ để đọc cây và bỏ phiếu nhị phân."""

def gini(labels):
    """List nhãn 0/1 không rỗng; sai báo ValueError."""
    if not labels or not set(labels).issubset({0, 1}):
        raise ValueError("Cần nhãn 0/1 không rỗng.")
    positive = sum(labels) / len(labels)
    return 1 - positive ** 2 - (1 - positive) ** 2

def majority_vote(labels):
    """List phiếu 0/1; hòa chọn 0 trong bài này; không đồng nhất cách forest trung bình xác suất."""
    if not labels or not set(labels).issubset({0, 1}):
        raise ValueError("Cần các phiếu 0/1 không rỗng.")
    return int(sum(labels) > len(labels) / 2)
