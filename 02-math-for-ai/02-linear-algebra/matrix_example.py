import numpy as np


def main():
    X = np.array([[1., 2.], [3., 4.], [5., 6.]])
    weights = np.array([2., 1.])
    bias = 1.
    print("Shape X:", X.shape)
    print("Shape weights:", weights.shape)
    print("Dự đoán:", (X @ weights + bias).tolist())
    print("Shape đầu ra:", (X @ weights + bias).shape)
    print("Shape ma trận chuyển vị:", X.T.shape)
    print("Nhân từng phần tử với weights:", (X * weights).tolist())
    A = np.array([[1., 2., 3.], [4., 5., 6.]])
    B = np.array([[1., 0.], [0., 1.], [1., 1.]])
    print("Tích A @ B:", (A @ B).tolist())


if __name__ == "__main__":
    main()
