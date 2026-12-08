import numpy as np


def matrix_product(left, right):
    left, right = np.asarray(left, dtype=float), np.asarray(right, dtype=float)
    if left.ndim != 2 or right.ndim != 2 or not left.size or not right.size:
        raise ValueError("Cần hai ma trận 2D không rỗng.")
    if left.shape[1] != right.shape[0]:
        raise ValueError("Số cột bên trái phải bằng số hàng bên phải.")
    return left @ right


def batch_predict(features, weights, bias):
    features, weights = np.asarray(features, dtype=float), np.asarray(weights, dtype=float)
    if np.ndim(bias) != 0:
        raise ValueError("Bias phải là một số.")
    if features.ndim != 2 or weights.ndim != 1 or not features.size or not weights.size:
        raise ValueError("features phải là ma trận 2D, weights là vector 1D không rỗng.")
    if features.shape[1] != weights.shape[0]:
        raise ValueError("Mỗi đặc trưng cần một trọng số tương ứng.")
    return features @ weights + bias
