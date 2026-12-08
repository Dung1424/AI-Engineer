import numpy as np


def predict(x, weight, bias):
    """Nhận mảng x 1D và hai tham số; trả ndarray dự đoán."""
    raise NotImplementedError("TODO 1: tính dự đoán tuyến tính")


def mean_squared_error(actual, predicted):
    """Hai mảng 1D hữu hạn, cùng độ dài >0; trường hợp sai báo ValueError."""
    raise NotImplementedError("TODO 2: tính MSE")


def fit_linear_regression(x, y, learning_rate=0.05, steps=800):
    """Khởi tạo w=b=0; trả dict có weight, bias, loss_history (steps+1 giá trị).

    Cả hai gradient dùng cùng tham số cũ. Kiểm tra shape, dữ liệu hữu hạn,
    learning_rate dương hữu hạn, steps nguyên dương; vi phạm báo ValueError.
    """
    raise NotImplementedError("TODO 3: tự viết vòng gradient descent")


if __name__ == "__main__":
    print("Hoàn thành các hàm rồi chạy run.py theo README.")
