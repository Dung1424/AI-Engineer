def linear_predict(x, weight, bias):
    """Nhận ba số hữu hạn; trả dự đoán tuyến tính cho một mẫu."""
    raise NotImplementedError("TODO 1: tính weight * x + bias")


def mean_absolute_error(actual, predicted):
    """Hai list số hữu hạn; rỗng hoặc lệch độ dài báo ValueError."""
    raise NotImplementedError("TODO 2: tính trung bình sai số tuyệt đối")


def mean_squared_error(actual, predicted):
    """Hai list số hữu hạn; rỗng hoặc lệch độ dài báo ValueError."""
    raise NotImplementedError("TODO 3: tính trung bình sai số bình phương")


if __name__ == "__main__":
    print("Tự viết ba hàm, rồi chạy check_exercises.py --module 06.")
