"""Theo dấu một bước giảm loss trong bài toán dự báo suất ăn."""

import csv
from pathlib import Path

import numpy as np


def run_case():
    path = Path(__file__).resolve().parents[1] / "data" / "meal_samples.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["split"] == "train"]
    x = np.array([float(row["table_count"]) for row in rows])
    y = np.array([float(row["meal_count"]) for row in rows])
    weight, bias = 2., 1.

    def loss(candidate_weight, candidate_bias):
        return float(np.mean((candidate_weight * x + candidate_bias - y) ** 2))

    predictions = weight * x + bias
    errors = predictions - y
    grad_weight = float(2 * np.mean(errors * x))
    grad_bias = float(2 * np.mean(errors))
    epsilon = 1e-5
    numerical_weight = (loss(weight + epsilon, bias) - loss(weight - epsilon, bias)) / (2 * epsilon)
    numerical_bias = (loss(weight, bias + epsilon) - loss(weight, bias - epsilon)) / (2 * epsilon)
    learning_rate = .1
    new_weight = weight - learning_rate * grad_weight
    new_bias = bias - learning_rate * grad_bias
    new_predictions = new_weight * x + new_bias
    print("Bước 1 — Tham số đang dùng:", weight, bias, "; dự đoán:", predictions.tolist())
    print("Bước 2 — Sai số:", errors.tolist(), "; MSE:", loss(weight, bias))
    print("Bước 3 — error*x:", (errors * x).tolist())
    print("Gradient theo weight và bias:", grad_weight, grad_bias)
    print("Đối chiếu bằng sai phân:", numerical_weight, numerical_bias)
    print("Bước 4 — Learning rate:", learning_rate, "; tham số mới:", new_weight, new_bias)
    print("Bước 5 — Dự đoán mới:", new_predictions.tolist(), "; MSE mới:", loss(new_weight, new_bias))
    print("Cả hai gradient dùng cùng bộ tham số cũ; bước lớn hơn chưa chắc giảm loss.")
    return {"initial_loss": loss(weight, bias), "grad_weight": grad_weight, "grad_bias": grad_bias,
            "numerical_gradients": [numerical_weight, numerical_bias], "weight": new_weight,
            "bias": new_bias, "predictions": new_predictions.tolist(), "final_loss": loss(new_weight, new_bias)}


if __name__ == "__main__":
    run_case()
