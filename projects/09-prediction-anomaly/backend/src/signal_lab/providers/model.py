"""Huấn luyện thật, chọn model trên validation, giữ test để đánh giá về sau."""

import hashlib
import io
import json

import joblib
import numpy as np
import sklearn
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import IsolationForest, RandomForestRegressor

from signal_lab.domain.errors import AppError
from signal_lab.domain.evaluation import alert_metrics, chronological_split, regression_metrics
from signal_lab.domain.schemas import ANOMALY_FEATURES, FEATURES

ENGINE = "rf-iforest-v1"
SEED = 42


def train(dataset, tail_percent):
    rows = dataset["rows"]
    split = chronological_split(len(rows))
    x = np.array([[row["features"][name] for name in FEATURES] for row in rows], dtype=np.float64)
    y = np.array([row["actual"] for row in rows], dtype=np.float64)
    anomaly_indices = [FEATURES.index(name) for name in ANOMALY_FEATURES]
    train_ids, val_ids, test_ids = split["train"], split["validation"], split["test"]
    baseline = DummyRegressor(strategy="mean").fit(x[train_ids], y[train_ids])
    forest = RandomForestRegressor(
        n_estimators=80, max_depth=6, min_samples_leaf=3, random_state=SEED, n_jobs=1
    ).fit(x[train_ids], y[train_ids])
    candidates = {"baseline_mean": baseline, "random_forest": forest}
    validation = {
        name: regression_metrics(y[val_ids], model.predict(x[val_ids]))
        for name, model in candidates.items()
    }
    selected = min(candidates, key=lambda name: (validation[name]["mae"], name != "baseline_mean"))
    model = candidates[selected]
    predictions, baseline_predictions = model.predict(x), baseline.predict(x)
    anomaly = IsolationForest(
        n_estimators=100,
        max_samples=min(256, len(train_ids)),
        contamination="auto",
        random_state=SEED,
        n_jobs=1,
    ).fit(x[train_ids][:, anomaly_indices])
    raw_scores = -anomaly.score_samples(x[:, anomaly_indices])
    threshold = float(np.quantile(raw_scores[train_ids], 1 - tail_percent / 100, method="linear"))
    alerts = raw_scores > threshold
    feature_stats = {}
    for index, name in enumerate(FEATURES):
        values = x[train_ids, index]
        feature_stats[name] = {
            "min": float(values.min()),
            "max": float(values.max()),
            "median": float(np.median(values)),
            "q25": float(np.quantile(values, 0.25)),
            "q75": float(np.quantile(values, 0.75)),
        }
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
        name: regression_metrics(y[test_ids], candidate.predict(x[test_ids]))
        for name, candidate in candidates.items()
    }
    baseline_mae = test["baseline_mean"]["mae"]
    improvement = (
        (baseline_mae - test[selected]["mae"]) / baseline_mae * 100 if baseline_mae else None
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
        "tail_percent": tail_percent,
        "threshold": threshold,
        "threshold_rule": "raw_score > train_quantile",
        "alert_evaluation": {
            phase: alert_metrics([rows[i]["incident"] for i in split[phase]], alerts[split[phase]])
            for phase in ("validation", "test")
        },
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
            "Model được chọn bằng validation nhưng kém baseline trên test; cần xem lại trước khi dùng."
        )
    if test[selected]["mae"] > validation[selected]["mae"] * 2:
        report["warnings"].append(
            "MAE test hơn gấp đôi validation; có thể có thay đổi phân phối hoặc giả định không còn phù hợp."
        )
    phase_by_index = {
        index: phase for phase in ("train", "validation", "test") for index in split[phase]
    }
    scored = []
    for index, row in enumerate(rows):
        if index not in phase_by_index:
            continue
        scored.append(
            {
                **row,
                "split": phase_by_index[index],
                "predicted": float(predictions[index]),
                "baseline": float(baseline_predictions[index]),
                "absolute_error": float(abs(predictions[index] - y[index])),
                "raw_score": float(raw_scores[index]),
                "margin": float(raw_scores[index] - threshold),
                "is_alert": bool(alerts[index]),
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
        "anomaly": anomaly,
        "threshold": threshold,
        "feature_stats": feature_stats,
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
        raise AppError("artifact_mismatch", "Thông tin model không khớp nguồn dữ liệu.", 409)
    return bundle


def predict(bundle, features):
    x = np.array([[features[name] for name in FEATURES]], dtype=np.float64)
    ax = np.array([[features[name] for name in ANOMALY_FEATURES]], dtype=np.float64)
    raw = float(-bundle["anomaly"].score_samples(ax)[0])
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
    return {
        "predicted": float(bundle["model"].predict(x)[0]),
        "baseline": float(bundle["baseline"].predict(x)[0]),
        "selected_model": bundle["selected_model"],
        "raw_score": raw,
        "threshold": bundle["threshold"],
        "margin": raw - bundle["threshold"],
        "is_alert": raw > bundle["threshold"],
        "deviations": sorted(deviations, key=lambda item: -item["scaled_distance"]),
        "warnings": warnings,
        "interpretation": "Chênh lệch với median train chỉ là mô tả đầu vào, không phải nguyên nhân hoặc giải thích đóng góp của IsolationForest.",
    }
