"""Một lượt fit, kiểm tra rồi dự đoán mới trên dữ liệu suất ăn tự tạo."""

import csv
from pathlib import Path

import numpy as np


def run_case():
    path = Path(__file__).resolve().parents[1] / "data" / "meal_samples.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    groups = {}
    for split in ["train", "validation", "test"]:
        selected = [row for row in rows if row["split"] == split]
        groups[split] = (np.array([float(row["table_count"]) for row in selected]),
                         np.array([float(row["meal_count"]) for row in selected]))
    x_train, y_train = groups["train"]
    weight, bias = 0., 0.
    learning_rate, steps = .05, 3000
    history = [float(np.mean((weight * x_train + bias - y_train) ** 2))]
    print("Bước 1 — Chia dữ liệu:", {split: len(values[0]) for split, values in groups.items()})
    print("Bước 2 — Khởi tạo weight=bias=0, MSE train:", history[0])
    for step in range(steps):
        errors = weight * x_train + bias - y_train
        grad_weight = float(2 * np.mean(errors * x_train))
        grad_bias = float(2 * np.mean(errors))
        weight, bias = weight - learning_rate * grad_weight, bias - learning_rate * grad_bias
        history.append(float(np.mean((weight * x_train + bias - y_train) ** 2)))
    print(f"Bước 3 — Sau {steps} bước, weight={weight:.6f}, bias={bias:.6f}")
    metrics = {}
    for split in ["train", "validation", "test"]:
        x, y = groups[split]
        predictions = weight * x + bias
        metrics[split] = float(np.mean((predictions - y) ** 2))
        print(f"Bước 4 — {split}: dự đoán={predictions.round(6).tolist()}, MSE={metrics[split]:.6f}")
    next_input = 7.
    next_prediction = weight * next_input + bias
    print(f"Bước 5 — Giữ tham số cố định, {next_input:g} bàn mới → dự báo {next_prediction:.6f} suất.")
    print("Bước 6 — Khi có số suất thực tế, mới tính được sai số cho dự báo mới.")
    print("Không điều chỉnh cấu hình từ test trong ví dụ này; các tập rất nhỏ chỉ để thấy luồng.")
    print("Model chỉ dùng số bàn; số đơn giao trong dữ liệu đã bị bỏ qua nên train loss còn lớn hơn 0.")
    return {"weight": weight, "bias": bias, "loss_history": history, "metrics": metrics,
            "next_input": next_input, "next_prediction": next_prediction}


if __name__ == "__main__":
    run_case()
