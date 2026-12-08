"""Đọc một lần fit và một lần predict bằng dữ liệu rất nhỏ."""
import numpy as np
from sklearn.linear_model import LinearRegression

def main():
    features = np.array([[1.], [2.], [3.]])
    target = np.array([3., 5., 7.])
    model = LinearRegression().fit(features, target)
    print("X có shape:", features.shape, "; y:", target.shape)
    print("Hệ số học được:", model.coef_.tolist(), "; phần nền:", model.intercept_)
    print("Đầu vào mới 4 cho dự đoán:", model.predict([[4.]]).tolist())
    print("Gọi predict không cập nhật hệ số:", model.coef_.tolist())
    print("Ba mẫu tự tạo chỉ để đọc luồng; chưa chứng minh hiệu quả thực tế.")

if __name__ == "__main__":
    main()
