import math


def predict(x, weight, bias):
    return weight * x + bias


def main():
    x, target, weight, bias = 2., 6., 2., 1.
    prediction = predict(x, weight, bias)
    error = prediction - target
    print("Dự đoán:", prediction)
    print("Giá trị thật:", target)
    print("Sai số có dấu:", error)
    print("Sai số tuyệt đối:", abs(error))
    print("Sai số bình phương:", error ** 2)
    actual = [3., 5., 7.]
    predicted = [2., 5., 9.]
    errors = [estimate - truth for truth, estimate in zip(actual, predicted)]
    print("MAE:", sum(abs(value) for value in errors) / len(errors))
    print("MSE:", sum(value ** 2 for value in errors) / len(errors))
    print("Logarit cơ số 2 của 8:", math.log2(8))
    print("Hàm mũ tại 0:", math.exp(0))


if __name__ == "__main__":
    main()
