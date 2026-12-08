import numpy as np


def matrix_product(left, right):
    """Hai ma trận 2D không rỗng; chiều trong không khớp báo ValueError."""
    raise NotImplementedError("TODO 1: kiểm tra shape rồi dùng @")


def batch_predict(features, weights, bias):
    """features 2D không rỗng, weights 1D; trả ndarray 1D. Sai shape báo ValueError."""
    raise NotImplementedError("TODO 2: một dự đoán cho mỗi hàng của features")


if __name__ == "__main__":
    print("Đọc shape trước khi tính kết quả, rồi kiểm tra phần 02.")
