"""Tự kiểm tra bài toán; mặc định chạy phần người học tự viết."""

import argparse
import importlib.util
import math
from pathlib import Path

STAGE = Path(__file__).resolve().parent
MODULES = {
    "01": ("01-algebra-and-functions", [("Đại số nền", "exercises.py", "check_algebra")]),
    "02": ("02-linear-algebra", [("Vector", "exercises.py", "check_vectors"),
                                  ("Ma trận", "matrix_exercises.py", "check_matrices")]),
    "03": ("03-statistics", [("Thống kê", "exercises.py", "check_statistics")]),
    "04": ("04-probability", [("Xác suất", "exercises.py", "check_probability")]),
    "05": ("05-calculus", [("Gradient", "exercises.py", "check_calculus")]),
    "06": ("06-optimization-and-ml", [("Loss", "loss_exercises.py", "check_loss"),
                                      ("Vòng học", "exercises.py", "check_training")]),
}


def close(actual, expected, tolerance=1e-7):
    assert math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance), (
        f"Nhận {actual!r}, cần gần {expected!r}."
    )


def rejects(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("Đầu vào không hợp lệ phải báo ValueError.")


def check_loss(module):
    close(module.linear_predict(2, 2, 1), 5)
    close(module.linear_predict(-2, 1.5, -1), -4)
    actual, predicted = [3, 5, 7], [2, 5, 9]
    close(module.mean_absolute_error(actual, predicted), 1)
    close(module.mean_squared_error(actual, predicted), 5 / 3)
    for function, expected in [(module.mean_absolute_error, 2), (module.mean_squared_error, 4)]:
        close(function([0, 0], [-2, 2]), expected)
        rejects(function, [], [])
        rejects(function, [1], [1, 2])
    assert actual == [3, 5, 7] and predicted == [2, 5, 9], "Không sửa dữ liệu đầu vào."


def check_vectors(module):
    a, b = [3, 4], [1, 2]
    close(module.dot_product(a, b), 11)
    close(module.vector_norm(a), 5)
    close(module.vector_norm([0, 0]), 0)
    close(module.cosine_similarity(a, b), 11 / (5 * math.sqrt(5)))
    close(module.cosine_similarity(a, [6, 8]), 1)
    close(module.cosine_similarity(a, [-3, -4]), -1)
    close(module.cosine_similarity(a, [4, -3]), 0)
    close(module.dot_product([1, -2, 3], [4, 0, -1]), 1)
    close(module.cosine_similarity([1, 0, 1], [0, 2, 0]), 0)
    rejects(module.dot_product, [1], [1, 2])
    rejects(module.dot_product, [], [])
    rejects(module.vector_norm, [])
    rejects(module.cosine_similarity, [0, 0], b)
    rejects(module.cosine_similarity, a, [0, 0])
    assert a == [3, 4] and b == [1, 2], "Không sửa dữ liệu đầu vào."


def check_matrices(module):
    import numpy as np
    left = np.array([[1., 2., 3.], [4., 5., 6.]])
    right = np.array([[1., 0.], [0., 1.], [1., 1.]])
    np.testing.assert_allclose(module.matrix_product(left, right), [[4, 5], [10, 11]])
    features = np.array([[1., 2.], [3., 4.], [5., 6.]])
    weights = np.array([2., 1.])
    result = module.batch_predict(features, weights, 1)
    assert isinstance(result, np.ndarray) and result.shape == (3,), "Cần ndarray có shape (3,)."
    np.testing.assert_allclose(result, [5, 11, 17])
    rejects(module.matrix_product, [1, 2], right)
    rejects(module.matrix_product, left, [[1, 2]])
    rejects(module.matrix_product, [], [])
    rejects(module.batch_predict, features, [[2], [1]], 1)
    rejects(module.batch_predict, features, [2], 1)
    rejects(module.batch_predict, features, weights, [1, 2, 3])
    rejects(module.batch_predict, [], [], 0)
    np.testing.assert_array_equal(left, [[1, 2, 3], [4, 5, 6]])
    np.testing.assert_array_equal(features, [[1, 2], [3, 4], [5, 6]])
    np.testing.assert_array_equal(weights, [2, 1])


def check_statistics(module):
    values = [6, 2, 4]
    close(module.mean(values), 4)
    close(module.median(values), 4)
    close(module.median([100, 2, 6, 4]), 5)
    close(module.variance(values), 8 / 3)
    close(module.variance(values, ddof=1), 4)
    close(module.variance([5]), 0)
    close(module.pearson_correlation([1, 2, 3], [2, 4, 6]), 1)
    close(module.pearson_correlation([1, 2, 3], [6, 4, 2]), -1)
    close(module.pearson_correlation([-1, 0, 1], [1, 0, 1]), 0)
    for function in [module.mean, module.median, module.variance]:
        rejects(function, [])
    rejects(module.variance, [5], ddof=1)
    rejects(module.variance, values, ddof=2)
    rejects(module.pearson_correlation, [1, 1], [2, 3])
    rejects(module.pearson_correlation, [1, 2], [1])
    assert values == [6, 2, 4], "Median cần sắp xếp bản sao, không sửa list gốc."


def check_probability(module):
    close(module.conditional_probability(40, 50), .8)
    close(module.conditional_probability(40, 60), 2 / 3)
    close(module.conditional_probability(0, 10), 0)
    rejects(module.conditional_probability, 1, 0)
    rejects(module.conditional_probability, 11, 10)
    rejects(module.conditional_probability, -1, 10)
    rejects(module.conditional_probability, 1.5, 10)
    close(module.bayes_posterior(.6, 2 / 3, .25), .8)
    close(module.bayes_posterior(.01, .9, .1), 1 / 12)
    close(module.bayes_posterior(0, .9, .1), 0)
    close(module.bayes_posterior(1, .9, .1), 1)
    rejects(module.bayes_posterior, .5, 0, 0)
    rejects(module.bayes_posterior, -.1, .9, .1)
    rejects(module.bayes_posterior, .5, math.nan, .1)
    close(module.binomial_probability(2, 3, .5), .375)
    close(module.binomial_probability(0, 0, .5), 1)
    close(module.binomial_probability(0, 4, 0), 1)
    close(module.binomial_probability(4, 4, 1), 1)
    close(module.binomial_probability(1, 4, 0), 0)
    close(sum(module.binomial_probability(k, 6, .3) for k in range(7)), 1)
    rejects(module.binomial_probability, 4, 3, .5)
    rejects(module.binomial_probability, 1, 3, 1.1)
    rejects(module.binomial_probability, 1, 3.5, .5)


def check_calculus(module):
    import numpy as np
    close(module.finite_difference(lambda x: x * x, 3), 6)
    close(module.finite_difference(lambda x: x ** 3, 2), 12)
    close(module.finite_difference(math.sin, .7), math.cos(.7))
    rejects(module.finite_difference, lambda x: x * x, 3, epsilon=0)
    rejects(module.finite_difference, lambda x: x * x, 3, epsilon=math.nan)
    np.testing.assert_allclose(module.linear_gradients([2], [5], 1, 0), [-12, -6])
    np.testing.assert_allclose(module.linear_gradients([1, 2], [3, 5], 1, 0), [-8, -5])
    x, y = np.array([0., .5, 2.]), np.array([1., 2., 5.])
    weight, bias, epsilon = .7, -.2, 1e-5
    def loss(w, b):
        return float(np.mean((w * x + b - y) ** 2))
    numerical = [(loss(weight + epsilon, bias) - loss(weight - epsilon, bias)) / (2 * epsilon),
                 (loss(weight, bias + epsilon) - loss(weight, bias - epsilon)) / (2 * epsilon)]
    np.testing.assert_allclose(module.linear_gradients(x, y, weight, bias), numerical, rtol=1e-6)
    rejects(module.linear_gradients, [], [], 1, 0)
    rejects(module.linear_gradients, [1, 2], [1], 1, 0)
    rejects(module.linear_gradients, [[1]], [[1]], 1, 0)
    rejects(module.linear_gradients, [math.nan], [1], 1, 0)
    np.testing.assert_array_equal(x, [0, .5, 2])
    np.testing.assert_array_equal(y, [1, 2, 5])


def check_training(module):
    import numpy as np
    prediction = module.predict([0, 2, 6], 2, 1)
    assert isinstance(prediction, np.ndarray) and prediction.shape == (3,), "Predict cần trả ndarray 1D."
    np.testing.assert_allclose(prediction, [1, 5, 13])
    close(module.mean_squared_error([3, 5, 7], [2, 5, 9]), 5 / 3)
    x, y = np.array([0., 1., 2., 3.]), np.array([1., 3., 5., 7.])
    first = module.fit_linear_regression(x, y, learning_rate=.05, steps=1)
    close(first["weight"], .85)
    close(first["bias"], .4)
    np.testing.assert_allclose(first["loss_history"], [21, 7.05875])
    model = module.fit_linear_regression(x, y)
    close(model["weight"], 2, tolerance=1e-5)
    close(model["bias"], 1, tolerance=1e-5)
    close(module.predict([6], model["weight"], model["bias"])[0], 13, tolerance=1e-5)
    history = np.asarray(model["loss_history"])
    assert history.shape == (801,), "History cần loss ban đầu và 800 loss sau cập nhật."
    close(history[-1], module.mean_squared_error(y, module.predict(x, model["weight"], model["bias"])))
    assert np.isfinite(history).all() and np.all(np.diff(history) <= 1e-12), "Loss của bộ dữ liệu và learning rate này phải giảm."
    other = module.fit_linear_regression([-1, 0, 1], [3, 1, -1], learning_rate=.1, steps=300)
    close(other["weight"], -2, tolerance=1e-5)
    close(other["bias"], 1, tolerance=1e-5)
    for left, right in [([], []), ([1, 2], [1]), ([[1]], [[1]]), ([math.nan], [1])]:
        rejects(module.fit_linear_regression, left, right)
        rejects(module.mean_squared_error, left, right)
    for rate in [0, -1, math.nan]:
        rejects(module.fit_linear_regression, x, y, learning_rate=rate)
    for steps in [0, 1.5]:
        rejects(module.fit_linear_regression, x, y, steps=steps)
    np.testing.assert_array_equal(x, [0, 1, 2, 3])
    np.testing.assert_array_equal(y, [1, 3, 5, 7])


def check_algebra(module):
    close(module.percent_change(80, 100), .25)
    close(module.percent_change(100, 80), -.2)
    close(module.percent_change(20, 0), -1)
    rejects(module.percent_change, 0, 20)
    rejects(module.percent_change, 10, math.inf)
    close(module.solve_affine(4, 10, 30), 5)
    close(module.solve_affine(-2, 3, 11), -4)
    close(module.solve_affine(1 / 3, 2, 6), 12)
    rejects(module.solve_affine, 0, 3, 3)
    rejects(module.solve_affine, 0, 3, 5)
    close(module.linear_predict(2, 2, 1), 5)
    close(module.linear_predict(-2, 1.5, -1), -4)
    rejects(module.linear_predict, math.nan, 2, 1)
    values = [2, -3, 4]
    close(module.sum_of_squares(values), 29)
    assert values == [2, -3, 4], "Không sửa list đầu vào."
    rejects(module.sum_of_squares, [])
    rejects(module.sum_of_squares, [math.nan])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--module", choices=MODULES)
    selection.add_argument("--all", action="store_true")
    parser.add_argument("--source", choices=["exercises", "solutions"], default="exercises")
    args = parser.parse_args()
    if args.source == "solutions":
        print("Đang kiểm tra đáp án tham khảo; không đánh dấu người học đã hoàn thành.")
    selected = list(MODULES) if args.all else [args.module]
    passed_modules = passed_groups = total_groups = 0
    for number in selected:
        folder, groups = MODULES[number]
        module_passed = True
        for label, filename, checker in groups:
            total_groups += 1
            filename = filename.replace("exercises", args.source)
            path = STAGE / folder / filename
            try:
                specification = importlib.util.spec_from_file_location(f"part_{number}_{path.stem}", path)
                implementation = importlib.util.module_from_spec(specification)
                specification.loader.exec_module(implementation)
                globals()[checker](implementation)
            except NotImplementedError as exc:
                print(f"CHƯA XONG | Phần {number} / {label}: {exc}")
                module_passed = False
            except ModuleNotFoundError as exc:
                print(f"THIẾU THƯ VIỆN | Phần {number} / {label}: {exc}. Xem 00-setup.")
                module_passed = False
            except Exception as exc:
                print(f"CẦN SỬA | Phần {number} / {label}: {type(exc).__name__}: {exc}")
                module_passed = False
            else:
                passed_groups += 1
                print(f"ĐẠT | Phần {number} / {label}")
        passed_modules += int(module_passed)
    print(f"Kết quả: {passed_modules}/{len(selected)} phần; {passed_groups}/{total_groups} nhóm code đạt kiểm tra.")
    print("Các câu tính tay và giải thích vẫn cần tự đối chiếu riêng.")
    return 0 if passed_modules == len(selected) else 1


if __name__ == "__main__":
    raise SystemExit(main())
