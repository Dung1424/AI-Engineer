import math
import numpy as np


def predict(x, weight, bias):
    return weight * np.asarray(x, dtype=float) + bias


def _paired_arrays(left, right):
    left, right = np.asarray(left, dtype=float), np.asarray(right, dtype=float)
    if left.ndim != 1 or right.ndim != 1 or left.shape != right.shape or not left.size:
        raise ValueError("Cần hai mảng 1D cùng độ dài và không rỗng.")
    if not np.isfinite(left).all() or not np.isfinite(right).all():
        raise ValueError("Dữ liệu phải hữu hạn.")
    return left, right


def mean_squared_error(actual, predicted):
    actual, predicted = _paired_arrays(actual, predicted)
    return float(np.mean((predicted - actual) ** 2))


def fit_linear_regression(x, y, learning_rate=0.05, steps=800):
    x, y = _paired_arrays(x, y)
    if not math.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("Learning rate phải dương và hữu hạn.")
    if type(steps) is not int or steps < 1:
        raise ValueError("Số bước phải là số nguyên dương.")
    weight, bias = 0., 0.
    history = [mean_squared_error(y, predict(x, weight, bias))]
    for step in range(steps):
        with np.errstate(over="ignore", invalid="ignore"):
            error = predict(x, weight, bias) - y
            grad_weight = float(2 * np.mean(error * x))
            grad_bias = float(2 * np.mean(error))
            weight = weight - learning_rate * grad_weight
            bias = bias - learning_rate * grad_bias
            loss = mean_squared_error(y, predict(x, weight, bias))
        if not math.isfinite(loss):
            raise ValueError("Loss không còn hữu hạn; hãy giảm learning rate và kiểm tra dữ liệu.")
        history.append(loss)
    return {"weight": weight, "bias": bias, "loss_history": history}
