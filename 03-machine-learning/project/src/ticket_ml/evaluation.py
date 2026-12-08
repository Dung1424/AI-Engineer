"""Điểm xác suất, ngưỡng quyết định và metric có lớp dương rõ ràng."""

import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)


def positive_probabilities(pipeline, features):
    positions = np.flatnonzero(pipeline.classes_ == 1)
    if len(positions) != 1:
        raise ValueError("Model không có đúng một lớp dương mang nhãn 1.")
    return pipeline.predict_proba(features)[:, int(positions[0])]


def classification_metrics(actual, probabilities, threshold=.5):
    predictions = (np.asarray(probabilities) >= threshold).astype(int)
    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(actual, predictions)),
        "precision": float(precision_score(actual, predictions, zero_division=0)),
        "recall": float(recall_score(actual, predictions, zero_division=0)),
        "f1": float(f1_score(actual, predictions, zero_division=0)),
        "average_precision": float(average_precision_score(actual, probabilities)),
        "roc_auc": float(roc_auc_score(actual, probabilities)),
        "confusion_matrix": confusion_matrix(actual, predictions, labels=[0, 1]).tolist(),
    }


def select_threshold(actual, probabilities):
    """Chọn F1 trên validation; hòa điểm ưu tiên precision rồi ngưỡng cao hơn."""
    candidates = [classification_metrics(actual, probabilities, threshold)
                  for threshold in np.linspace(.2, .8, 13)]
    best = max(candidates, key=lambda item: (item["f1"], item["precision"], item["threshold"]))
    return best["threshold"], candidates
