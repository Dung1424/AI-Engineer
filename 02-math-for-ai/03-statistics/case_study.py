"""Fit thống kê trên train rồi áp dụng cùng quy tắc cho dữ liệu mới."""

import csv
from pathlib import Path

import numpy as np


def standardize(values, mean, std):
    if np.any(std == 0):
        raise ValueError("Có cột không biến thiên; cần xử lý cột hằng trước khi chia std.")
    return (values - mean) / std


def run_case():
    path = Path(__file__).resolve().parents[1] / "data" / "meal_samples.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    features = np.array([[float(row["table_count"]), float(row["delivery_order_count"])] for row in rows])
    if not np.isfinite(features).all() or np.any(features < 0):
        raise ValueError("Số bàn và số đơn giao phải không âm và hữu hạn; kiểm tra nguồn dữ liệu.")
    train_mask = np.array([row["split"] == "train" for row in rows])
    train_features = features[train_mask]
    mean = np.mean(train_features, axis=0)
    std = np.std(train_features, axis=0, ddof=0)
    normalized_train = standardize(train_features, mean, std)
    new_features = np.array([[4., 1.]])
    normalized_new = standardize(new_features, mean, std)
    print("Bước 1 — Kiểm tra dữ liệu, giữ nguyên cách chia train/validation/test.")
    print("Bước 2 — Chỉ lấy train:", train_features.tolist())
    print("Mean theo cột:", mean.tolist(), "; std chia n:", std.tolist())
    print("Bước 3 — Chuẩn hóa train:", normalized_train.round(6).tolist())
    print("Mean sau chuẩn hóa:", np.mean(normalized_train, axis=0).round(6).tolist())
    print("Phương sai chia n sau chuẩn hóa:", np.var(normalized_train, axis=0).round(6).tolist())
    print("Bước 4 — Áp dụng cùng mean/std cho ngày mới:", normalized_new.round(6).tolist())
    print("Bước 5 — Lưu thứ tự cột, mean, std cùng model để dùng lại khi dự đoán.")
    print("Nếu dùng sai cả sáu ngày để tính mean, kết quả sẽ là:", np.mean(features, axis=0).tolist())
    print("Không đưa vector đã chuẩn hóa vào bộ trọng số vốn dành cho dữ liệu thô.")
    return {"mean": mean.tolist(), "std": std.tolist(), "normalized_train": normalized_train.tolist(),
            "normalized_new": normalized_new.tolist(), "all_data_mean": np.mean(features, axis=0).tolist()}


if __name__ == "__main__":
    run_case()
