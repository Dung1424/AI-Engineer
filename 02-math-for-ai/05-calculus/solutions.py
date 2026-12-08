import math
import numpy as np


def finite_difference(function, point, epsilon=1e-5):
    if not math.isfinite(epsilon) or epsilon <= 0:
        raise ValueError("Bước sai phân phải dương và hữu hạn.")
    return (function(point + epsilon) - function(point - epsilon)) / (2 * epsilon)


def linear_gradients(x, y, weight, bias):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.ndim != 1 or y.ndim != 1 or x.shape != y.shape or not x.size:
        raise ValueError("Cần hai mảng 1D cùng độ dài và không rỗng.")
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Dữ liệu phải hữu hạn.")
    error = weight * x + bias - y
    return float(2 * np.mean(error * x)), float(2 * np.mean(error))
