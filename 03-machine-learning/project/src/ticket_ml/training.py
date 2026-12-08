"""Từ CSV tới model và báo cáo; mọi bước lựa chọn diễn ra trước khi đọc metric test."""

import argparse
import hashlib
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold

from ticket_ml.artifacts import save_bundle
from ticket_ml.config import DATA_PATH, FEATURES, MODEL_VERSION, OUTPUT_DIR, RANDOM_STATE, TARGET
from ticket_ml.data import DatasetSplits, load_dataset, split_dataset
from ticket_ml.evaluation import classification_metrics, positive_probabilities, select_threshold
from ticket_ml.preprocessing import build_pipeline
from ticket_ml.reporting import write_plots, write_reports


def fit_candidates(train: pd.DataFrame):
    """Hàm này chỉ nhận train, không có quyền đọc validation/test."""
    folds = StratifiedKFold(n_splits=4, shuffle=True, random_state=RANDOM_STATE)
    candidates = [
        ("logistic_regression", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
         {"classifier__C": [.1, 1., 10.]}),
        ("random_forest", RandomForestClassifier(n_estimators=80, random_state=RANDOM_STATE, n_jobs=1),
         {"classifier__max_depth": [3, None], "classifier__min_samples_leaf": [3, 8]}),
    ]
    records, fitted = [], []
    for name, estimator, parameters in candidates:
        search = GridSearchCV(build_pipeline(estimator), parameters, scoring="average_precision",
                              cv=folds, refit=True, n_jobs=1, error_score="raise", return_train_score=True)
        search.fit(train[FEATURES], train[TARGET])
        for index, params in enumerate(search.cv_results_["params"]):
            records.append({"model": name, "parameters": params,
                            "mean_cv_ap": float(search.cv_results_["mean_test_score"][index]),
                            "std_cv_ap": float(search.cv_results_["std_test_score"][index]),
                            "mean_train_ap": float(search.cv_results_["mean_train_score"][index])})
        fitted.append((float(search.best_score_), name, search.best_estimator_, search.best_params_))
    score, name, pipeline, parameters = max(fitted, key=lambda item: item[0])
    return pipeline, name, parameters, score, records


def train_and_evaluate(splits: DatasetSplits):
    pipeline, name, params, cv_score, candidates = fit_candidates(splits.train)
    validation_scores = positive_probabilities(pipeline, splits.validation[FEATURES])
    threshold, threshold_records = select_threshold(splits.validation[TARGET], validation_scores)
    baseline = build_pipeline(DummyClassifier(strategy="prior"))
    baseline.fit(splits.train[FEATURES], splits.train[TARGET])
    baseline_threshold, _ = select_threshold(splits.validation[TARGET], positive_probabilities(baseline, splits.validation[FEATURES]))
    # Đến đây mới chấm test: model, cấu hình và ngưỡng đã cố định.
    test_scores = positive_probabilities(pipeline, splits.test[FEATURES])
    test_predictions = (test_scores >= threshold).astype(int)
    report = {
        "model_version": MODEL_VERSION, "selected_model": name, "best_parameters": params,
        "selection_metric": "average_precision", "best_cv_ap": cv_score,
        "candidates": candidates, "threshold": threshold, "validation_thresholds": threshold_records,
        "baseline_threshold": baseline_threshold,
        "train": classification_metrics(splits.train[TARGET], positive_probabilities(pipeline, splits.train[FEATURES]), threshold),
        "validation": classification_metrics(splits.validation[TARGET], validation_scores, threshold),
        "test": classification_metrics(splits.test[TARGET], test_scores, threshold),
        "baseline_test": classification_metrics(splits.test[TARGET], positive_probabilities(baseline, splits.test[FEATURES]), baseline_threshold),
        "sizes": {split: len(getattr(splits, split)) for split in ["train", "validation", "test"]},
        "positive_rates": {split: float(getattr(splits, split)[TARGET].mean()) for split in ["train", "validation", "test"]},
        "features": FEATURES, "random_state": RANDOM_STATE,
        "data_kind": "Dữ liệu giả lập, không phải kết quả kiểm chứng trên sản phẩm thật",
        "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__},
    }
    errors = splits.test.copy()
    errors["predicted_probability"] = test_scores
    errors["predicted_label"] = test_predictions
    errors["confidence_error"] = abs(test_scores - errors[TARGET])
    errors = errors.loc[errors[TARGET] != errors["predicted_label"]].sort_values("confidence_error", ascending=False)
    report["test_error_count"] = len(errors)
    slices = []
    groups = splits.test["channel"].fillna("missing")
    for group in sorted(groups.unique()):
        mask = (groups == group).to_numpy()
        actual = splits.test[TARGET].to_numpy()[mask]
        predicted = test_predictions[mask]
        # Nhóm có thể chỉ có một lớp: không tính AUC cho bảng cắt nhỏ này.
        from sklearn.metrics import f1_score, precision_score, recall_score
        slices.append({"channel": group, "count": int(mask.sum()), "positive_rate": float(actual.mean()),
                       "precision": float(precision_score(actual, predicted, zero_division=0)),
                       "recall": float(recall_score(actual, predicted, zero_division=0)),
                       "f1": float(f1_score(actual, predicted, zero_division=0))})
    manifest = pd.concat([getattr(splits, split)[["ticket_id"]].assign(split=split)
                          for split in ["train", "validation", "test"]], ignore_index=True)
    bundle = {"pipeline": pipeline, "threshold": threshold, "features": FEATURES,
              "model_version": MODEL_VERSION, "sklearn_version": sklearn.__version__}
    return bundle, report, errors, pd.DataFrame(slices), manifest


def train_model(data_path: Path = DATA_PATH, output_dir: Path = OUTPUT_DIR, plots: bool = True):
    frame = load_dataset(data_path)
    bundle, report, errors, slices, manifest = train_and_evaluate(split_dataset(frame))
    report["dataset_sha256"] = hashlib.sha256(data_path.read_bytes()).hexdigest()
    write_reports(output_dir, report, errors, slices, manifest)
    save_bundle(output_dir / "model.joblib", bundle)
    if plots:
        write_plots(output_dir, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args()
    report = train_model(args.data, args.output, not args.no_plots)
    print("Model được chọn bằng CV trên train:", report["selected_model"])
    print(f"Ngưỡng chọn trên validation: {report['threshold']:.3f}")
    print(f"Test AP={report['test']['average_precision']:.4f}; baseline AP={report['baseline_test']['average_precision']:.4f}")
    print(f"Test F1={report['test']['f1']:.4f}; số lỗi để phân tích={report['test_error_count']}")
    print("Báo cáo và pipeline:", args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
