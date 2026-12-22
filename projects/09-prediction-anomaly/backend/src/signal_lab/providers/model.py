"""Huấn luyện đa mô hình thật, khoảng tin cậy P10–P90, PSI Drift, bất thường 2 tầng và chấm điểm lô."""

import hashlib
import io
import json

import joblib
import numpy as np
import sklearn
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import (
    HistGradientBoostingRegressor,
    IsolationForest,
    RandomForestRegressor,
)

from signal_lab.domain.errors import AppError
from signal_lab.domain.evaluation import (
    alert_metrics,
    build_psi_bins,
    chronological_split,
    compute_drift_report,
    regression_metrics,
)
from signal_lab.domain.schemas import ANOMALY_FEATURES, FEATURES

ENGINE = "aiops-multi-v2"
SEED = 42
THRESHOLD_GRID = (1, 2, 3, 5, 8, 10, 15)
DRIFT_FEATURES = [*ANOMALY_FEATURES, "previous_tickets"]


class SeasonalNaiveRegressor:
    """Baseline chuỗi thời gian chuẩn thực tế: dự đoán giờ tới bằng đúng lượng ticket giờ liền trước."""

    def __init__(self, lag_index):
        self.lag_index = lag_index

    def fit(self, x, y):
        return self

    def predict(self, x):
        return np.asarray(x[:, self.lag_index], dtype=np.float64)


def _compute_feature_reasons(features_dict, feature_stats):
    """Tính top đặc trưng vận hành lệch mạnh nhất so với phân phối train (robust z-score)."""
    reasons = []
    for name in ANOMALY_FEATURES:
        stats = feature_stats[name]
        val = float(features_dict[name])
        iqr = stats["q75"] - stats["q25"]
        scale = iqr / 1.349 if iqr > 1e-9 else (stats["std"] if stats.get("std", 0) > 1e-9 else 1.0)
        z = (val - stats["median"]) / scale
        if abs(z) >= 1.5:
            reasons.append(
                {
                    "feature": name,
                    "value": val,
                    "train_median": stats["median"],
                    "zscore": round(float(z), 2),
                    "direction": "high" if z > 0 else "low",
                }
            )
    reasons.sort(key=lambda item: -abs(item["zscore"]))
    return reasons[:2]


def _severity(raw_score, threshold, high_threshold, residual_anomaly=False):
    if raw_score > high_threshold:
        return "critical"
    if raw_score > threshold or residual_anomaly:
        return "warning"
    return "normal"


def train(dataset, tail_percent):
    rows = dataset["rows"]
    split = chronological_split(len(rows))
    x = np.array([[row["features"][name] for name in FEATURES] for row in rows], dtype=np.float64)
    y = np.array([row["actual"] for row in rows], dtype=np.float64)
    anomaly_indices = [FEATURES.index(name) for name in ANOMALY_FEATURES]
    lag_index = FEATURES.index("previous_tickets")
    train_ids, val_ids, test_ids = split["train"], split["validation"], split["test"]

    baseline = DummyRegressor(strategy="mean").fit(x[train_ids], y[train_ids])
    naive = SeasonalNaiveRegressor(lag_index).fit(x[train_ids], y[train_ids])
    forest = RandomForestRegressor(
        n_estimators=80, max_depth=6, min_samples_leaf=3, random_state=SEED, n_jobs=1
    ).fit(x[train_ids], y[train_ids])
    boosting = HistGradientBoostingRegressor(
        max_iter=100,
        max_depth=5,
        learning_rate=0.06,
        min_samples_leaf=10,
        random_state=SEED,
    ).fit(x[train_ids], y[train_ids])

    candidates = {
        "baseline_mean": baseline,
        "baseline_naive": naive,
        "random_forest": forest,
        "hist_gradient_boosting": boosting,
    }
    validation = {
        name: regression_metrics(y[val_ids], candidate.predict(x[val_ids]))
        for name, candidate in candidates.items()
    }
    # Ưu tiên MAE validation thấp nhất; nếu hòa tuyệt đối ưu tiên baseline đơn giản nhất.
    rank_tiebreak = {
        "baseline_mean": 0,
        "baseline_naive": 1,
        "random_forest": 2,
        "hist_gradient_boosting": 3,
    }
    selected = min(
        candidates, key=lambda name: (round(validation[name]["mae"], 9), rank_tiebreak[name])
    )
    model = candidates[selected]
    predictions = np.clip(model.predict(x), 0.0, None)
    baseline_predictions = baseline.predict(x)

    # Khoảng tin cậy dự đoán 90% (Conformal Prediction Interval) hiệu chuẩn trên tập validation.
    val_residuals = np.abs(y[val_ids] - predictions[val_ids])
    interval_half_width = float(np.quantile(val_residuals, 0.90, method="higher"))
    val_res_std = float(np.std(y[val_ids] - predictions[val_ids])) or 1.0
    lower_bounds = np.clip(predictions - interval_half_width, 0.0, None)
    upper_bounds = predictions + interval_half_width
    test_in_interval = np.logical_and(
        y[test_ids] >= lower_bounds[test_ids], y[test_ids] <= upper_bounds[test_ids]
    )
    interval_coverage_test = float(np.mean(test_in_interval))

    # Phát hiện bất thường đa biến (IsolationForest) + ngưỡng nghiêm trọng & đường cong đánh đổi ngưỡng.
    anomaly = IsolationForest(
        n_estimators=100,
        max_samples=min(256, len(train_ids)),
        contamination="auto",
        random_state=SEED,
        n_jobs=1,
    ).fit(x[train_ids][:, anomaly_indices])
    raw_scores = -anomaly.score_samples(x[:, anomaly_indices])
    train_scores = raw_scores[train_ids]
    threshold = float(np.quantile(train_scores, 1 - tail_percent / 100, method="linear"))
    high_tail = min(tail_percent / 3.0, 1.5)
    high_threshold = float(np.quantile(train_scores, 1 - high_tail / 100, method="linear"))
    alerts = raw_scores > threshold

    test_labels = [rows[i]["incident"] for i in test_ids]
    threshold_curve = []
    for pct in THRESHOLD_GRID:
        thr = float(np.quantile(train_scores, 1 - pct / 100, method="linear"))
        m = alert_metrics(test_labels, raw_scores[test_ids] > thr)
        threshold_curve.append({"tail_percent": pct, "threshold": thr, **m})

    # Hồ sơ đặc trưng trên train & phân vị PSI cho Data Drift.
    feature_stats = {}
    psi_bins = {}
    for index, name in enumerate(FEATURES):
        values = x[train_ids, index]
        feature_stats[name] = {
            "min": float(values.min()),
            "max": float(values.max()),
            "median": float(np.median(values)),
            "q25": float(np.quantile(values, 0.25)),
            "q75": float(np.quantile(values, 0.75)),
            "std": float(np.std(values)),
        }
        psi_bins[name] = build_psi_bins(values)

    drift_indices = [FEATURES.index(name) for name in DRIFT_FEATURES]
    drift_report = compute_drift_report(
        DRIFT_FEATURES, x[test_ids][:, drift_indices], psi_bins, feature_stats
    )

    split_info = {}
    for phase in ("train", "validation", "test"):
        indices = split[phase]
        split_info[phase] = {
            "count": len(indices),
            "start_at": rows[indices[0]]["observed_at"],
            "end_at": rows[indices[-1]]["observed_at"],
            "first_record": indices[0] + 1,
            "last_record": indices[-1] + 1,
        }
    test = {
        name: regression_metrics(y[test_ids], np.clip(candidate.predict(x[test_ids]), 0.0, None))
        for name, candidate in candidates.items()
    }
    baseline_mae = test["baseline_mean"]["mae"]
    improvement = (
        (baseline_mae - test[selected]["mae"]) / baseline_mae * 100 if baseline_mae else None
    )
    naive_mae = test["baseline_naive"]["mae"]
    improvement_vs_naive = (
        (naive_mae - test[selected]["mae"]) / naive_mae * 100 if naive_mae else None
    )

    report = {
        "engine": ENGINE,
        "sklearn_version": sklearn.__version__,
        "seed": SEED,
        "dataset_hash": dataset["hash"],
        "feature_order": FEATURES,
        "anomaly_features": ANOMALY_FEATURES,
        "selected_model": selected,
        "selection_rule": "validation_mae",
        "split": split_info,
        "purged_records": [index + 1 for index in split["purged"]],
        "validation": validation,
        "test": test,
        "test_improvement_percent": improvement,
        "test_improvement_vs_naive_percent": improvement_vs_naive,
        "interval_confidence": 0.90,
        "interval_half_width": interval_half_width,
        "interval_coverage_test": interval_coverage_test,
        "tail_percent": tail_percent,
        "threshold": threshold,
        "high_threshold": high_threshold,
        "threshold_rule": "raw_score > train_quantile",
        "alert_evaluation": {
            phase: alert_metrics([rows[i]["incident"] for i in split[phase]], alerts[split[phase]])
            for phase in ("validation", "test")
        },
        "threshold_curve": threshold_curve,
        "drift": drift_report,
        "feature_stats": feature_stats,
        "feature_importance": [
            {"name": name, "value": float(value)}
            for name, value in zip(FEATURES, forest.feature_importances_)
        ],
        "warnings": [
            "Các mẫu đóng kèm là mô phỏng; cần đánh giá riêng trước khi dùng cho hệ thống thật.",
            "Điểm IsolationForest và phần đuôi train không phải xác suất sự cố.",
            "Model chỉ fit trên train, chọn bằng validation; xem test nhiều lần để chỉnh model sẽ làm mất tính độc lập của test.",
        ],
    }
    if improvement is not None and improvement < 0:
        report["warnings"].append(
            "Model được chọn bằng validation nhưng kém baseline trung bình trên test; cần xem lại trước khi dùng."
        )
    if test[selected]["mae"] > validation[selected]["mae"] * 2:
        report["warnings"].append(
            "MAE test hơn gấp đôi validation; có thể có thay đổi phân phối hoặc giả định không còn phù hợp."
        )
    if drift_report["overall_status"] == "drift":
        report["warnings"].append(drift_report["summary"])

    phase_by_index = {
        index: phase for phase in ("train", "validation", "test") for index in split[phase]
    }
    scored = []
    for index, row in enumerate(rows):
        if index not in phase_by_index:
            continue
        res_z = float((y[index] - predictions[index]) / val_res_std)
        res_anom = abs(res_z) >= 3.0
        reasons = _compute_feature_reasons(row["features"], feature_stats)
        sev = _severity(float(raw_scores[index]), threshold, high_threshold, res_anom)
        scored.append(
            {
                **row,
                "split": phase_by_index[index],
                "predicted": float(predictions[index]),
                "lower_bound": float(lower_bounds[index]),
                "upper_bound": float(upper_bounds[index]),
                "baseline": float(baseline_predictions[index]),
                "absolute_error": float(abs(predictions[index] - y[index])),
                "residual_zscore": round(res_z, 2),
                "residual_anomaly": bool(res_anom),
                "raw_score": float(raw_scores[index]),
                "margin": float(raw_scores[index] - threshold),
                "is_alert": bool(alerts[index]),
                "severity": sev,
                "top_reasons": reasons,
            }
        )

    bundle = {
        "engine": ENGINE,
        "sklearn_version": sklearn.__version__,
        "dataset_hash": dataset["hash"],
        "features": FEATURES,
        "anomaly_features": ANOMALY_FEATURES,
        "model": model,
        "baseline": baseline,
        "naive": naive,
        "anomaly": anomaly,
        "threshold": threshold,
        "high_threshold": high_threshold,
        "interval_half_width": interval_half_width,
        "feature_stats": feature_stats,
        "psi_bins": psi_bins,
        "selected_model": selected,
    }
    target = io.BytesIO()
    joblib.dump(bundle, target, compress=3)
    artifact = target.getvalue()
    json.dumps({"report": report, "rows": scored}, allow_nan=False)
    return {"report": report, "rows": scored}, artifact


def load_bundle(artifact, expected_hash, dataset_hash, version):
    if hashlib.sha256(artifact).hexdigest() != expected_hash or version != sklearn.__version__:
        raise AppError(
            "artifact_mismatch",
            "Model hỏng hoặc khác phiên bản scikit-learn; cần huấn luyện lại.",
            409,
        )
    # Chỉ đọc artifact do worker của ứng dụng tạo. Không có endpoint upload model/pickle.
    bundle = joblib.load(io.BytesIO(artifact))
    if (
        bundle.get("engine") != ENGINE
        or bundle.get("features") != FEATURES
        or bundle.get("dataset_hash") != dataset_hash
        or bundle.get("sklearn_version") != version
    ):
        raise AppError(
            "artifact_mismatch",
            "Phiên bản engine model đã cũ hoặc không khớp nguồn dữ liệu; hãy huấn luyện lại một phiên bản mới.",
            409,
        )
    return bundle


def predict(bundle, features):
    x = np.array([[features[name] for name in FEATURES]], dtype=np.float64)
    ax = np.array([[features[name] for name in ANOMALY_FEATURES]], dtype=np.float64)
    pred = float(max(0.0, bundle["model"].predict(x)[0]))
    half = float(bundle.get("interval_half_width", 0.0))
    raw = float(-bundle["anomaly"].score_samples(ax)[0])
    threshold = float(bundle["threshold"])
    high_threshold = float(bundle.get("high_threshold", threshold))
    is_alert = raw > threshold
    deviations, warnings = [], []
    for name in FEATURES:
        stats = bundle["feature_stats"][name]
        scale = stats["q75"] - stats["q25"] or stats["max"] - stats["min"] or 1
        outside = not stats["min"] <= features[name] <= stats["max"]
        deviations.append(
            {
                "name": name,
                "value": features[name],
                **stats,
                "scaled_distance": abs(features[name] - stats["median"]) / scale,
                "outside_training": outside,
            }
        )
        if outside:
            warnings.append(
                f"{name} nằm ngoài min/max train; khả năng khái quát chưa được xác minh tại điểm này."
            )
    reasons = _compute_feature_reasons(features, bundle["feature_stats"])
    return {
        "predicted": pred,
        "lower_bound": max(0.0, pred - half),
        "upper_bound": pred + half,
        "interval_half_width": half,
        "baseline": float(bundle["baseline"].predict(x)[0]),
        "selected_model": bundle["selected_model"],
        "raw_score": raw,
        "threshold": threshold,
        "margin": raw - threshold,
        "is_alert": is_alert,
        "severity": _severity(raw, threshold, high_threshold),
        "top_reasons": reasons,
        "deviations": sorted(deviations, key=lambda item: -item["scaled_distance"]),
        "warnings": warnings,
        "interpretation": "Khoảng tin cậy 90% (P10–P90) được hiệu chuẩn từ phần dư validation; độ lệch z-score gợi ý đặc trưng vận hành biến động mạnh nhất.",
    }


def predict_batch(bundle, rows):
    """Chấm điểm hàng loạt cho file CSV vận hành mới, lọc giờ bất thường và tính PSI Data Drift so với train."""
    x = np.array([[row["features"][name] for name in FEATURES] for row in rows], dtype=np.float64)
    ax = np.array(
        [[row["features"][name] for name in ANOMALY_FEATURES] for row in rows], dtype=np.float64
    )
    preds = np.clip(bundle["model"].predict(x), 0.0, None)
    baselines = bundle["baseline"].predict(x)
    raw_scores = -bundle["anomaly"].score_samples(ax)
    half = float(bundle.get("interval_half_width", 0.0))
    threshold = float(bundle["threshold"])
    high_threshold = float(bundle.get("high_threshold", threshold))
    stats = bundle["feature_stats"]

    drift_indices = [FEATURES.index(name) for name in DRIFT_FEATURES]
    drift = compute_drift_report(
        DRIFT_FEATURES, x[:, drift_indices], bundle.get("psi_bins", {}), stats
    )

    scored = []
    alert_count = 0
    critical_count = 0
    for idx, row in enumerate(rows):
        pred = float(preds[idx])
        raw = float(raw_scores[idx])
        is_alert = raw > threshold
        sev = _severity(raw, threshold, high_threshold)
        if is_alert:
            alert_count += 1
        if sev == "critical":
            critical_count += 1
        scored.append(
            {
                "record": row["record"],
                "observed_at": row.get("observed_at", ""),
                "features": row["features"],
                "predicted": pred,
                "lower_bound": max(0.0, pred - half),
                "upper_bound": pred + half,
                "baseline": float(baselines[idx]),
                "raw_score": raw,
                "margin": raw - threshold,
                "is_alert": is_alert,
                "severity": sev,
                "top_reasons": _compute_feature_reasons(row["features"], stats),
            }
        )
    return {
        "selected_model": bundle["selected_model"],
        "threshold": threshold,
        "interval_half_width": half,
        "summary": {
            "total_rows": len(scored),
            "alert_count": alert_count,
            "critical_count": critical_count,
            "avg_predicted": float(np.mean(preds)) if preds.size else 0.0,
            "max_predicted": float(np.max(preds)) if preds.size else 0.0,
        },
        "drift": drift,
        "rows": scored,
    }
