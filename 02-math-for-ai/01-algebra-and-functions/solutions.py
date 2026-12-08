"""Đáp án để đối chiếu sau khi đã tự tính."""

import math


def percent_change(previous, current):
    if not math.isfinite(previous) or not math.isfinite(current) or previous <= 0:
        raise ValueError("Giá trị cũ phải dương; cả hai giá trị phải hữu hạn.")
    return (current - previous) / previous


def solve_affine(coefficient, offset, target):
    if not all(math.isfinite(value) for value in [coefficient, offset, target]) or coefficient == 0:
        raise ValueError("Cần số hữu hạn và một hệ số khác 0 để có nghiệm duy nhất.")
    return (target - offset) / coefficient


def linear_predict(x, weight, bias):
    if not all(math.isfinite(value) for value in [x, weight, bias]):
        raise ValueError("Đầu vào và hệ số phải hữu hạn.")
    return weight * x + bias


def sum_of_squares(values):
    if not values or not all(math.isfinite(value) for value in values):
        raise ValueError("Cần một list số hữu hạn không rỗng.")
    return sum(value ** 2 for value in values)
