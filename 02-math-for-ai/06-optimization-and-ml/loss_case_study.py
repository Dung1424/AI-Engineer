"""Đối chiếu hai quy tắc dự báo suất ăn rồi dùng một quy tắc cho đầu vào mới."""

import csv
from pathlib import Path

import numpy as np


def run_case():
    path = Path(__file__).resolve().parents[1] / "data" / "meal_samples.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["split"] == "train"]
    x = np.array([float(row["table_count"]) for row in rows])
    actual = np.array([float(row["meal_count"]) for row in rows])
    print("Bước 1 — Số bàn đã biết:", x.tolist())
    print("Số suất thực tế ghi nhận sau đó:", actual.tolist())
    candidates = []
    for model_id, weight, bias in [("model_a", 2., 1.), ("model_b", 1., 1.)]:
        predicted = weight * x + bias
        errors = predicted - actual
        result = {"model_id": model_id, "weight": weight, "bias": bias,
                  "predictions": predicted.tolist(), "errors": errors.tolist(),
                  "mae": float(np.mean(abs(errors))), "mse": float(np.mean(errors ** 2))}
        candidates.append(result)
        print(f"Bước 2 — Quy tắc {model_id}: dự đoán {predicted.tolist()}")
        print("Sai số:", errors.tolist(), "; bình phương:", (errors ** 2).tolist())
        print(f"Bước 3 — MAE={result['mae']:.6f}; MSE={result['mse']:.6f}")
    selected = min(candidates, key=lambda item: item["mse"])
    new_input = 4.
    new_prediction = selected["weight"] * new_input + selected["bias"]
    print("Bước 4 — Quy tắc có MSE thấp hơn trên ba dòng vừa xét:", selected["model_id"])
    print(f"Bước 5 — Với {new_input:g} bàn mới, dự báo {new_prediction:g} suất.")
    print("Chưa có số suất thật của đầu vào mới thì chưa tính loss cho nó.")
    return {"candidates": candidates, "new_input": new_input, "new_prediction": new_prediction}


if __name__ == "__main__":
    run_case()
