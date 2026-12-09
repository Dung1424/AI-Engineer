"""Quy tắc chia thời gian và metric; nhãn incident chỉ dùng đối chiếu."""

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
    return {
        "labeled_rows": len(known),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "alert_count": sum(bool(alert) for alert in alerts),
        "total_rows": len(alerts),
    }
