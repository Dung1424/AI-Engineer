import numpy as np


def finite_difference(function, point, epsilon=1e-5):
    """Sai phân trung tâm; epsilon phải dương và hữu hạn, còn lại báo ValueError."""
    raise NotImplementedError("TODO 1: [f(x+h)-f(x-h)] / (2*h)")


def linear_gradients(x, y, weight, bias):
    """Hai mảng 1D số hữu hạn, cùng độ dài >0; trả (grad_weight, grad_bias) của MSE."""
    raise NotImplementedError("TODO 2: tính cả hai gradient tại cùng bộ tham số")


if __name__ == "__main__":
    print("Tính tay một mẫu rồi hai mẫu trước khi kiểm tra phần 05.")
