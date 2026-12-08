"""Kiểm tra bài tự viết; các câu lý thuyết vẫn cần tự giải thích riêng."""

import argparse
import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = {"01": "01-foundations", "02": "02-data-and-splitting", "03": "03-regression",
           "04": "04-classification", "05": "05-model-families", "06": "06-validation-and-tuning",
           "07": "07-unsupervised-learning", "08": "08-project-and-api"}


def close(actual, expected):
    assert math.isclose(actual, expected, rel_tol=1e-7, abs_tol=1e-7), f"Nhận {actual}, cần gần {expected}."


def rejects(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("Đầu vào sai cần báo ValueError theo docstring.")


def check_01(module):
    rows = [{"id": "b", "x": 2, "z": 3, "y": 1}, {"id": "a", "x": 5, "z": 7, "y": 0}]
    features, target = module.make_xy(rows, ["z", "x"], "y")
    assert features == [[3, 2], [7, 5]] and target == [1, 0], "Giữ đúng hàng và thứ tự đặc trưng."
    rejects(module.make_xy, rows, ["y"], "y")
    rejects(module.make_xy, rows, ["missing"], "y")
    rejects(module.make_xy, [], ["x"], "y")


def check_02(module):
    labels = [0] * 30 + [1] * 20
    result = module.split_indices(labels)
    assert set(result) == {"train", "validation", "test"}
    assert [len(result[key]) for key in ["train", "validation", "test"]] == [30, 10, 10]
    sets = [set(result[key]) for key in ["train", "validation", "test"]]
    assert not sets[0] & sets[1] and not sets[0] & sets[2] and not sets[1] & sets[2]
    assert set.union(*sets) == set(range(50)), "Không mất hoặc nhân đôi mẫu."
    for group in sets:
        close(sum(labels[index] for index in group) / len(group), .4)
    assert result == module.split_indices(labels), "Seed cố định cần tái tạo cách chia."
    rejects(module.split_indices, [])


def check_03(module):
    close(module.constant_mean([2, 4, 9]), 5)
    result = module.regression_metrics([3, 5, 7], [2, 5, 9])
    close(result["mae"], 1)
    close(result["mse"], 5 / 3)
    close(result["rmse"], math.sqrt(5 / 3))
    close(module.regression_metrics([0, 0], [-2, 2])["mse"], 4)
    rejects(module.constant_mean, [])
    rejects(module.regression_metrics, [], [])
    rejects(module.regression_metrics, [1], [1, 2])
    rejects(module.regression_metrics, [math.nan], [1])


def check_04(module):
    counts = module.confusion_counts([1, 0, 1, 0], [1, 1, 0, 0])
    assert counts == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}
    metrics = module.binary_metrics({"tp": 40, "fp": 10, "fn": 20, "tn": 30})
    for name, expected in [("precision", .8), ("recall", 2 / 3), ("accuracy", .7), ("f1", 8 / 11)]:
        close(metrics[name], expected)
    assert module.apply_threshold([.2, .5, .8], .5) == [0, 1, 1]
    assert all(value == 0 for value in module.binary_metrics({"tp": 0, "fp": 0, "fn": 0, "tn": 0}).values())
    rejects(module.confusion_counts, [1], [2])
    rejects(module.binary_metrics, {"tp": -1, "fp": 0, "fn": 0, "tn": 0})
    rejects(module.apply_threshold, [math.nan], .5)
    rejects(module.apply_threshold, [.1], 2)


def check_05(module):
    close(module.gini([0, 0, 1, 1]), .5)
    close(module.gini([1, 1, 1, 0]), .375)
    close(module.gini([1, 1]), 0)
    assert module.majority_vote([1, 1, 0]) == 1
    assert module.majority_vote([1, 0]) == 0, "Quy tắc hòa của bài là chọn 0."
    rejects(module.gini, [])
    rejects(module.majority_vote, [2])


def check_06(module):
    close(module.choose_threshold([1, 0, 1, 0], [.9, .7, .4, .2], [.1, .3, .5]), .3)
    close(module.choose_threshold([0, 1], [.3, .3], [.2, .3, .4]), .3)
    rejects(module.choose_threshold, [1], [.8], [])
    rejects(module.choose_threshold, [1], [math.nan], [.5])
    rejects(module.choose_threshold, [1, 0], [.8], [.5])


def check_07(module):
    import numpy as np
    np.testing.assert_array_equal(module.assign_clusters([[1], [2], [8], [9]], [[1.5], [8.5]]), [0, 0, 1, 1])
    np.testing.assert_array_equal(module.assign_clusters([[0]], [[-1], [1]]), [0])
    np.testing.assert_allclose(module.project_points([[1, 1], [2, 2], [3, 3]], [2, 2], [1, 1]), [-math.sqrt(2), 0, math.sqrt(2)])
    rejects(module.assign_clusters, [[1, 2]], [[1]])
    rejects(module.project_points, [[1, 2]], [0, 0], [0, 0])


def check_08(module):
    response = {"needs_follow_up": 1, "predicted_probability": .7, "threshold": .6, "model_version": "v1"}
    assert module.validate_prediction_response(response) == response
    rejects(module.validate_prediction_response, {**response, "needs_follow_up": 0})
    rejects(module.validate_prediction_response, {**response, "predicted_probability": math.nan})
    rejects(module.validate_prediction_response, {**response, "model_version": ""})
    rejects(module.validate_prediction_response, {**response, "extra": True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--module", choices=MODULES)
    selection.add_argument("--all", action="store_true")
    parser.add_argument("--source", choices=["exercises", "solutions"], default="exercises")
    args = parser.parse_args()
    selected = list(MODULES) if args.all else [args.module]
    if args.source == "solutions":
        print("Đang kiểm tra đáp án tham khảo; không tự đánh dấu người học hoàn thành.")
    passed = 0
    for number in selected:
        path = ROOT / MODULES[number] / f"{args.source}.py"
        try:
            specification = importlib.util.spec_from_file_location(f"exercise_{number}_{args.source}", path)
            module = importlib.util.module_from_spec(specification)
            specification.loader.exec_module(module)
            globals()[f"check_{number}"](module)
        except NotImplementedError as exc:
            print(f"CHƯA XONG | Phần {number}: {exc}")
        except ModuleNotFoundError as exc:
            print(f"THIẾU THƯ VIỆN | Phần {number}: {exc}. Xem 00-setup.")
        except Exception as exc:
            print(f"CẦN SỬA | Phần {number}: {type(exc).__name__}: {exc}")
        else:
            passed += 1
            print(f"ĐẠT | Phần {number}: {MODULES[number]}")
    print(f"Kết quả: {passed}/{len(selected)} phần đạt kiểm tra code.")
    return 0 if passed == len(selected) else 1


if __name__ == "__main__":
    raise SystemExit(main())
