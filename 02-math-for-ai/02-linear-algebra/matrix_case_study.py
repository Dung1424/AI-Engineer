"""Tính hai đóng góp cho mỗi ngày và dự báo một batch ngày mới."""

import csv
from pathlib import Path

import numpy as np


def run_case():
    path = Path(__file__).resolve().parents[1] / "data" / "meal_samples.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["split"] == "train"]
    features = np.array([[float(row["table_count"]), float(row["delivery_order_count"])] for row in rows])
    actual = np.array([float(row["meal_count"]) for row in rows])
    weights, bias = np.array([2., 1.]), 1.
    contributions = features * weights
    predictions = features @ weights + bias
    print("Bước 1 — Mỗi hàng là một ngày; cột theo thứ tự số bàn, số đơn giao.")
    print("Ma trận:", features.tolist(), "; shape:", features.shape)
    print("Bước 2 — Trọng số cho hai cột:", weights.tolist(), "; bias:", bias)
    print("Bước 3 — Đóng góp từng đặc trưng:", contributions.tolist())
    print("Bước 4 — Cộng đóng góp và bias:", predictions.tolist(), "; shape:", predictions.shape)
    mse = float(np.mean((predictions - actual) ** 2))
    print("MSE trên các dòng đã biết nhãn:", mse)
    new_features = np.array([[4., 1.], [1., 3.]])
    new_predictions = new_features @ weights + bias
    print("Bước 5 — Hai ngày mới:", new_features.tolist(), "; dự báo:", new_predictions.tolist())
    print("Các hệ số được chọn sẵn cho minh họa; phép nhân ma trận chưa tự học ra chúng.")
    return {"features": features.tolist(), "contributions": contributions.tolist(),
            "predictions": predictions.tolist(), "mse": mse, "new_predictions": new_predictions.tolist()}


if __name__ == "__main__":
    run_case()
