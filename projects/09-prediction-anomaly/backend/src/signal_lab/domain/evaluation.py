"""Quy tắc chia thời gian, metric hồi quy/cảnh báo và giám sát trôi dữ liệu (PSI)."""

import math

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from signal_lab.domain.errors import AppError


def chronological_split(count):
    if count < 120:
        raise AppError("insufficient_rows", "Cần ít nhất 120 giờ.", 422)
    train_end = int(count * 0.6)
    validation_start = train_end + 1
    validation_end = validation_start + int(count * 0.2)
    test_start = validation_end + 1
    return {
        "train": list(range(train_end)),
        "validation": list(range(validation_start, validation_end)),
        "test": list(range(test_start, count)),
        "purged": [train_end, validation_end],
    }


def regression_metrics(actual, prediction):
    return {
        "mae": float(mean_absolute_error(actual, prediction)),
        "rmse": float(math.sqrt(mean_squared_error(actual, prediction))),
        "r2": float(r2_score(actual, prediction))
        if len(actual) > 1 and np.var(actual) > 0
        else None,
        "count": len(actual),
    }


def alert_metrics(labels, alerts):
    known = [(label, bool(alert)) for label, alert in zip(labels, alerts) if label is not None]
    tp = sum(label == 1 and alert for label, alert in known)
    fp = sum(label == 0 and alert for label, alert in known)
    fn = sum(label == 1 and not alert for label, alert in known)
    tn = sum(label == 0 and not alert for label, alert in known)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (
        (2 * precision * recall / (precision + recall))
        if precision is not None and recall is not None and (precision + recall) > 0
        else None
    )
    return {
        "labeled_rows": len(known),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "alert_count": sum(bool(alert) for alert in alerts),
        "total_rows": len(alerts),
    }


def build_psi_bins(train_values, max_bins=10):
    """Tạo ranh giới các khoảng phân vị trên tập train để đo Population Stability Index (PSI)."""
    arr = np.asarray(train_values, dtype=np.float64)
    if arr.size == 0:
        return {"edges": [], "expected": []}
    quantiles = np.linspace(0.0, 1.0, max_bins + 1)
    edges = np.unique(np.quantile(arr, quantiles))
    if len(edges) < 2:
        val = float(edges[0])
        return {"edges": [val - 1e-6, val + 1e-6], "expected": [1.0]}
    counts = _bin_counts(arr, edges)
    expected = (counts / max(arr.size, 1)).tolist()
    return {"edges": [float(e) for e in edges], "expected": [float(p) for p in expected]}


def _bin_counts(values, edges):
    arr = np.asarray(values, dtype=np.float64)
    inner = edges[1:-1]
    bins = np.searchsorted(inner, arr, side="right")
    counts = np.bincount(bins, minlength=len(edges) - 1)
    return counts.astype(np.float64)


def compute_psi_for_feature(values, bin_spec):
    """Tính chỉ số PSI giữa phân phối mới và phân phối train gốc."""
    edges = bin_spec.get("edges") or []
    expected = bin_spec.get("expected") or []
    arr = np.asarray(values, dtype=np.float64)
    if len(edges) < 2 or not expected or arr.size == 0:
        return 0.0
    actual_counts = _bin_counts(arr, np.asarray(edges, dtype=np.float64))
    expected_pct = np.asarray(expected, dtype=np.float64)
    # Với lô nhỏ (< 60 dòng, ví dụ 1 ca 24 giờ), gộp cặp bin liền kề và làm mượt
    # Dirichlet để tránh nhiễu ô trống ngẫu nhiên gây báo động drift giả.
    if arr.size < 60 and expected_pct.size >= 6:
        pairs = expected_pct.size // 2
        actual_counts = np.array(
            [actual_counts[2 * i] + actual_counts[2 * i + 1] for i in range(pairs)]
            + ([actual_counts[-1]] if expected_pct.size % 2 else []),
            dtype=np.float64,
        )
        expected_pct = np.array(
            [expected_pct[2 * i] + expected_pct[2 * i + 1] for i in range(pairs)]
            + ([expected_pct[-1]] if expected_pct.size % 2 else []),
            dtype=np.float64,
        )
    prior_strength = 15.0 if arr.size < 60 else 0.0
    actual_pct = (actual_counts + prior_strength * expected_pct) / (arr.size + prior_strength)
    eps = 1e-4
    a = np.clip(actual_pct, eps, 1.0)
    e = np.clip(expected_pct, eps, 1.0)
    psi = float(np.sum((a - e) * np.log(a / e)))
    return max(0.0, psi)


def classify_psi(psi):
    if psi >= 0.25:
        return "drift"
    if psi >= 0.10:
        return "moderate"
    return "stable"


def compute_drift_report(feature_names, matrix, psi_bins, feature_stats):
    """Đánh giá Data Drift (PSI) trên toàn bộ đặc trưng so với phân phối tập train."""
    items = []
    arr = np.asarray(matrix, dtype=np.float64)
    for idx, name in enumerate(feature_names):
        col = arr[:, idx] if arr.size else np.array([], dtype=np.float64)
        psi = compute_psi_for_feature(col, psi_bins.get(name, {}))
        status = classify_psi(psi)
        train_med = float(feature_stats[name]["median"])
        new_med = float(np.median(col)) if col.size else train_med
        items.append(
            {
                "name": name,
                "psi": round(psi, 4),
                "status": status,
                "train_median": train_med,
                "current_median": new_med,
            }
        )
    items.sort(key=lambda item: -item["psi"])
    max_psi = items[0]["psi"] if items else 0.0
    overall = classify_psi(max_psi)
    drifted = [item["name"] for item in items if item["status"] == "drift"]
    moderate = [item["name"] for item in items if item["status"] == "moderate"]
    if overall == "drift":
        summary = (
            f"Phát hiện trôi phân phối mạnh (PSI tối đa {max_psi:.2f}) ở cột "
            f"{', '.join(drifted)}; nên huấn luyện lại model (Retrain) với dữ liệu mới."
        )
    elif overall == "moderate":
        summary = (
            f"Có dịch chuyển phân phối nhẹ (PSI tối đa {max_psi:.2f}) ở cột "
            f"{', '.join(moderate)}; cần theo dõi sát MAE và cảnh báo."
        )
    else:
        summary = f"Phân phối dữ liệu ổn định so với tập train (PSI tối đa {max_psi:.2f} < 0,10)."
    return {
        "overall_status": overall,
        "max_psi": round(max_psi, 4),
        "drifted_features": drifted,
        "moderate_features": moderate,
        "summary": summary,
        "features": items,
    }
