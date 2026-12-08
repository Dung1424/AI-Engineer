import math


def mean(values):
    if not values:
        raise ValueError("Trung bình không xác định cho danh sách rỗng.")
    return sum(values) / len(values)


def median(values):
    if not values:
        raise ValueError("Trung vị không xác định cho danh sách rỗng.")
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def variance(values, ddof=0):
    if ddof not in (0, 1) or len(values) <= ddof:
        raise ValueError("Cần ddof bằng 0 hoặc 1 và số phần tử lớn hơn ddof.")
    center = mean(values)
    return sum((value - center) ** 2 for value in values) / (len(values) - ddof)


def pearson_correlation(x, y):
    if len(x) != len(y) or len(x) < 2:
        raise ValueError("Cần hai danh sách cùng độ dài và có ít nhất hai phần tử.")
    center_x, center_y = mean(x), mean(y)
    dx = [value - center_x for value in x]
    dy = [value - center_y for value in y]
    denominator = math.sqrt(sum(value ** 2 for value in dx) * sum(value ** 2 for value in dy))
    if denominator == 0:
        raise ValueError("Tương quan không xác định khi một dãy là hằng số.")
    return max(-1., min(1., sum(a * b for a, b in zip(dx, dy)) / denominator))
