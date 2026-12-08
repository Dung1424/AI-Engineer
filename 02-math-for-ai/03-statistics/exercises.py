import math


def mean(values):
    """List số hữu hạn, không rỗng; tự tính bằng sum/len."""
    raise NotImplementedError("TODO 1: tính trung bình")


def median(values):
    """Tự sắp xếp một bản sao; xử lý cả độ dài chẵn và lẻ; không sửa values."""
    raise NotImplementedError("TODO 2: tìm trung vị")


def variance(values, ddof=0):
    """ddof chỉ nhận 0 hoặc 1; mẫu số n-ddof phải dương, còn lại báo ValueError."""
    raise NotImplementedError("TODO 3: tổng bình phương độ lệch chia n-ddof")


def pearson_correlation(x, y):
    """Hai list cùng độ dài >=2; dãy hằng hoặc sai chiều báo ValueError."""
    raise NotImplementedError("TODO 4: chuẩn hóa tích các độ lệch")


if __name__ == "__main__":
    print("Viết bằng Python thường rồi đối chiếu với NumPy ở ví dụ.")
