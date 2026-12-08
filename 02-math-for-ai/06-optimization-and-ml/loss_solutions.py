def linear_predict(x, weight, bias):
    return weight * x + bias


def mean_absolute_error(actual, predicted):
    if not actual or len(actual) != len(predicted):
        raise ValueError("Hai danh sách phải cùng độ dài và không rỗng.")
    return sum(abs(estimate - truth) for truth, estimate in zip(actual, predicted)) / len(actual)


def mean_squared_error(actual, predicted):
    if not actual or len(actual) != len(predicted):
        raise ValueError("Hai danh sách phải cùng độ dài và không rỗng.")
    return sum((estimate - truth) ** 2 for truth, estimate in zip(actual, predicted)) / len(actual)
