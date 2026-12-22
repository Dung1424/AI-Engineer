import copy
import hashlib

import numpy as np
import pytest

from signal_lab.domain.errors import AppError
from signal_lab.domain.evaluation import alert_metrics, chronological_split, regression_metrics
from signal_lab.domain.schemas import ANOMALY_FEATURES, FEATURES
from signal_lab.providers.dataset import parse_batch_csv
from signal_lab.providers.model import load_bundle, predict, predict_batch, train


def test_time_split_gap_and_feature_whitelist(source):
    split = chronological_split(720)
    assert [len(split[key]) for key in ("train", "validation", "test")] == [432, 144, 142]
    assert split["purged"] == [432, 577]
    assert max(split["train"]) + 1 < min(split["validation"])
    assert max(split["validation"]) + 1 < min(split["test"])
    assert "next_hour_tickets" not in FEATURES and "incident" not in FEATURES
    assert "previous_tickets" not in ANOMALY_FEATURES


def test_real_training_beats_baseline_on_stable_sample_and_roundtrip(source):
    result, artifact = train(source, 5)
    report = result["report"]
    assert report["selected_model"] in {"random_forest", "hist_gradient_boosting"}
    selected = report["selected_model"]
    assert report["test"][selected]["mae"] < report["test"]["baseline_mean"]["mae"]
    assert "baseline_naive" in report["test"]
    assert "hist_gradient_boosting" in report["test"]
    assert report["interval_half_width"] > 0
    assert 0.5 <= report["interval_coverage_test"] <= 1.0
    assert len(report["threshold_curve"]) == 7
    assert report["drift"]["overall_status"] in {"stable", "moderate", "drift"}
    assert len(result["rows"]) == 718
    assert report["alert_evaluation"]["test"]["fn"] > 0
    bundle = load_bundle(
        artifact, hashlib.sha256(artifact).hexdigest(), source["hash"], report["sklearn_version"]
    )
    row = next(row for row in result["rows"] if row["split"] == "test")
    inference = predict(bundle, row["features"])
    assert inference["predicted"] == pytest.approx(row["predicted"])
    assert inference["lower_bound"] == pytest.approx(row["lower_bound"])
    assert inference["upper_bound"] == pytest.approx(row["upper_bound"])
    assert inference["raw_score"] == pytest.approx(row["raw_score"])
    assert inference["is_alert"] == row["is_alert"]
    assert inference["severity"] == row["severity"]
    # Batch scoring + live PSI check
    csv_lines = [
        "observed_at,hour,day_of_week,active_users,requests_per_minute,error_rate,latency_ms,previous_tickets",
        "2026-10-01T00:00:00Z,10,1,1650,240,0.014,165,98",
        "2026-10-01T01:00:00Z,11,1,5200,790,0.125,840,340",
    ]
    batch_rows = parse_batch_csv("\n".join(csv_lines).encode("utf-8"))
    batch_out = predict_batch(bundle, batch_rows)
    assert batch_out["summary"]["total_rows"] == 2
    assert batch_out["rows"][1]["is_alert"] is True
    assert len(batch_out["rows"][1]["top_reasons"]) >= 1
    assert "max_psi" in batch_out["drift"]


def test_incident_labels_never_change_fit_and_future_data_never_change_selection(source):
    first, _ = train(source, 5)
    changed = copy.deepcopy(source)
    for row in changed["rows"]:
        row["incident"] = 1 - row["incident"]
    second, _ = train(changed, 5)
    assert first["report"]["threshold"] == second["report"]["threshold"]
    np.testing.assert_allclose(
        [r["raw_score"] for r in first["rows"]], [r["raw_score"] for r in second["rows"]]
    )
    assert first["report"]["validation"] == second["report"]["validation"]
    for row in changed["rows"][578:]:
        row["actual"] += 500
        row["features"]["active_users"] += 20000
    third, _ = train(changed, 5)
    assert first["report"]["selected_model"] == third["report"]["selected_model"]
    assert first["report"]["validation"] == third["report"]["validation"]
    assert first["report"]["feature_stats"] == third["report"]["feature_stats"]
    assert first["report"]["threshold"] == third["report"]["threshold"]


def test_constant_target_has_no_r2_and_tie_prefers_baseline(source):
    changed = copy.deepcopy(source)
    for row in changed["rows"]:
        row["actual"] = 7
    result, _ = train(changed, 5)
    assert result["report"]["selected_model"] == "baseline_mean"
    assert result["report"]["test"]["baseline_mean"]["r2"] is None
    assert regression_metrics([1, 1], [2, 2])["r2"] is None


def test_missing_labels_and_no_alert_denominators():
    metric = alert_metrics([1, 0, None], [True, True, True])
    assert metric["labeled_rows"] == 2 and metric["tp"] == 1 and metric["fp"] == 1
    assert metric["alert_count"] == 3 and metric["precision"] == 0.5
    assert alert_metrics([None], [False])["recall"] is None
    assert alert_metrics([0], [False])["precision"] is None


def test_corrupt_or_version_mismatched_artifact_is_rejected_before_load(monkeypatch):
    monkeypatch.setattr(
        "signal_lab.providers.model.joblib.load",
        lambda _: pytest.fail("Không được load artifact chưa kiểm"),
    )
    for sha, version in [("wrong", "1.6.1"), (hashlib.sha256(b"bad").hexdigest(), "0.0.0")]:
        with pytest.raises(AppError):
            load_bundle(b"bad", sha, "source", version)
