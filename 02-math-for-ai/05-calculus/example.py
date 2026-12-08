import numpy as np


def main():
    point, epsilon = 3., 1e-5
    approximate = ((point + epsilon) ** 2 - (point - epsilon) ** 2) / (2 * epsilon)
    print("Đạo hàm x² tại x=3 theo công thức:", 2 * point)
    print("Đối chiếu bằng sai phân:", round(approximate, 6))
    x, y = np.array([2.]), np.array([5.])
    weight, bias, learning_rate = 1., 0., 0.1
    error = weight * x + bias - y
    grad_weight = float(2 * np.mean(error * x))
    grad_bias = float(2 * np.mean(error))
    print("Loss ban đầu:", float(np.mean(error ** 2)))
    print("Gradient theo w:", grad_weight, "; theo b:", grad_bias)
    weight = weight - learning_rate * grad_weight
    bias = bias - learning_rate * grad_bias
    print("Tham số sau một bước:", round(weight, 6), round(bias, 6))
    print("Loss mới:", float(np.mean((weight * x + bias - y) ** 2)))


if __name__ == "__main__":
    main()
